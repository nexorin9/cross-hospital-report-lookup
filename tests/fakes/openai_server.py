"""本地 OpenAI-compatible 协议替身（仅测试数据层，非最终对接方式）。

用 urllib 的自定义 handler 思路不方便，这里直接提供一个 callable transport，
签名与 model.gateway.default_transport 一致，返回 chat/completions 响应 JSON 字符串。
五类场景由 mode 控制：ok / timeout / http_error / unparseable / breaker。

明确标注：本替身只用于测试协议交互，不是产品的最终对接方式；产品默认走
model.gateway.default_transport（真实 HTTP 出站 + Bearer 凭据）。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from report_lookup.model.errors import ModelCallError

FAKE_MARKER = "TEST_DOUBLE_NOT_REAL_PLATFORM"


class FakeOpenAIServer:
    """可调用的协议替身；记录每次调用，供断言回写计数等。"""

    def __init__(self, mode: str = "ok", fail_times: int = 0) -> None:
        self.mode = mode
        self.fail_times = fail_times
        self.calls: List[Dict[str, Any]] = []
        self.outbound_writes = 0  # 断言熔断后零回写（替身不模拟回写）

    def __call__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float,
        body: Dict[str, Any],
    ) -> str:
        self.calls.append({"url": base_url, "model": model, "body": body, "marker": FAKE_MARKER})
        if self.mode == "timeout":
            raise ModelCallError("TIMEOUT", "fake timeout")
        if self.mode == "http_error":
            raise ModelCallError("HTTP_ERROR", "fake 500")
        if self.mode == "flaky" and self.fail_times > 0:
            self.fail_times -= 1
            raise ModelCallError("CONNECTION_REFUSED", "fake transient")
        if self.mode == "unparseable":
            content = "this is not json at all, no fields here"
        else:
            fields = [
                {
                    "name": "外院结论",
                    "value": "血常规未见异常",
                    "block_id": "b0001",
                    "snippet": "诊断意见: 血常规未见异常",
                    "page": 1,
                }
            ]
            content = json.dumps(
                {"fields": fields, "prompt_version": body.get("metadata", {}).get("prompt_version", "")},
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "id": "chatcmpl-fake",
                "object": "chat.completion",
                "model": model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": content}}],
            },
            ensure_ascii=False,
        )


def make_content(fields: List[Dict[str, Any]], prompt_version: str = "") -> str:
    """测试辅助：包一层 chat/completions 响应。"""
    inner = json.dumps({"fields": fields, "prompt_version": prompt_version}, ensure_ascii=False)
    return json.dumps(
        {"choices": [{"message": {"content": inner}}]},
        ensure_ascii=False,
    )
