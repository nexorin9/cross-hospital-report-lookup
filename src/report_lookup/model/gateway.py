"""单一 OpenAI-compatible ModelGateway（任务 9 / 38-42）。

业务层只经本网关调用模型：base_url / api_key / model / timeout 全从环境变量或
Settings 读，不 import 厂商 SDK。请求体固定（messages / response_format /
temperature=0），响应经三级容错解析 + schema 校验才出值。

- 缺 model_api_key 或 model_base_url → MissingCredential（CLI 非零退出，不降级）；
- 错误统一映射为 ModelCallError 稳定错误码（errors.py）；
- 可重试错误走 retry_sync + CircuitBreaker；熔断打开 → CircuitOpen（unavailable）；
- 每次调用留 model_calls[] 审计元数据（audit.py）。

transport 可注入：默认用标准库 urllib 走 HTTP；测试注入本地协议替身
（tests/fakes/openai_server.py），替身只在测试数据层，不是最终对接方式。
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from ..config import MissingCredential, Settings
from . import audit
from .breaker import CircuitOpen, CircuitBreaker
from .errors import ModelCallError, classify_http_status, from_http_status, map_exception
from .json_tolerant import parse_tolerant
from .retry import retry_sync
from .schema import validate_payload

TOLERANT_LEVELS = {"strict", "candidates", "regex"}


@dataclass
class GatewayResult:
    """一次网关调用的完整结果（供业务层构造 Field 与审计）。"""

    payload: Dict[str, Any]
    call: Any  # ModelCall
    attempts: int = 1


def default_transport(
    base_url: str, api_key: str, model: str, timeout: float, body: Dict[str, Any]
) -> str:
    """默认 HTTP 传输：POST {base_url}/chat/completions（OpenAI-compatible）。"""
    url = base_url.rstrip("/") + "/chat/completions"
    raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=raw,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


class ModelGateway:
    """OpenAI-compatible 网关：单一入口，全部协议能力内聚在此。"""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        transport: Optional[Callable[[str, str, str, float, Dict[str, Any]], str]] = None,
        breaker: Optional[CircuitBreaker] = None,
        max_attempts: int = 3,
    ) -> None:
        self.settings = settings or Settings.from_env()
        self.transport = transport or default_transport
        self.breaker = breaker or CircuitBreaker(threshold=self.settings.breaker_threshold)
        self.max_attempts = max_attempts

    def check_credentials(self) -> None:
        """缺 model_base_url / model_api_key / model_name → 显式失败（非零退出）。"""
        absent = [k for k in ("model_base_url", "model_api_key", "model_name") if not getattr(self.settings, k)]
        if absent:
            raise MissingCredential(absent)

    def build_body(
        self, messages: List[Dict[str, str]], prompt_version: str = ""
    ) -> Dict[str, Any]:
        """固定请求体结构：messages + response_format(json_object) + temperature=0。"""
        return {
            "model": self.settings.model_name,
            "messages": messages,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "metadata": {"prompt_version": prompt_version},
        }

    def _extract_content(self, raw: str) -> str:
        """从 chat/completions 响应里取 choices[0].message.content。"""
        try:
            payload = json.loads(raw)
            return payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelCallError("UNPARSEABLE", "响应缺少 choices[0].message.content: %s" % exc)

    def call(
        self,
        messages: List[Dict[str, str]],
        prompt_version: str = "",
        block_ids: Optional[List[str]] = None,
    ) -> GatewayResult:
        """发起一次结构化调用：校验凭据 → 熔断检查 → 重试 → 容错解析 → schema 校验。"""
        self.check_credentials()
        self.breaker.check()  # 熔断打开 → CircuitOpen（业务层判 unavailable）

        body = self.build_body(messages, prompt_version)
        block_ids = block_ids or []
        started = time.monotonic()

        def do_request() -> str:
            return self.transport(
                self.settings.model_base_url,
                self.settings.model_api_key,
                self.settings.model_name,
                self.settings.model_timeout,
                body,
            )

        result, attempts, last_error = retry_sync(
            do_request,
            max_attempts=self.max_attempts,
            sleeper=time.sleep,
        )
        if last_error is not None:
            self.breaker.record_failure()
            raise last_error

        latency_ms = int((time.monotonic() - started) * 1000)
        raw = str(result)
        content = self._extract_content(raw)

        parsed = parse_tolerant(content)
        call_meta = audit.make_call(
            model=self.settings.model_name,
            prompt_version=prompt_version,
            block_ids=block_ids,
            latency_ms=latency_ms,
            tokens=0,
            raw_response=content,
            tolerant_level=parsed.level,
        )
        if parsed.payload is None or parsed.level not in TOLERANT_LEVELS:
            self.breaker.record_failure()
            raise ModelCallError("UNPARSEABLE", "三级容错解析均失败")
        ok, reason, cleaned, _ignored = validate_payload(parsed.payload)
        if not ok:
            self.breaker.record_failure()
            raise ModelCallError("SCHEMA_INVALID", reason)
        self.breaker.record_success()
        return GatewayResult(payload=cleaned, call=call_meta, attempts=attempts)
