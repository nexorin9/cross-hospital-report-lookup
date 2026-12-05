"""可审计调用元数据 model_calls[]（任务 40）。

每次模型调用留七项元数据：ts / model / prompt_version / block_ids /
latency_ms / tokens / result_hash，落 runs/<run_id>/model_calls.jsonl，
并随出站回写载荷 model_calls[] 带出（字段规范见 spec.md）。
result_hash 为响应内容 sha256，便于校验响应是否被改写。
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List

from ..models import ModelCall


def result_hash(content: str) -> str:
    """响应内容哈希（截断 16 位，便于日志阅读，仍可核对）。"""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def now_ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_call(
    model: str,
    prompt_version: str,
    block_ids: Iterable[str],
    latency_ms: int,
    tokens: int,
    raw_response: str,
    tolerant_level: str = "strict",
    ts: str = "",
) -> ModelCall:
    """构造一条调用元数据。ts 可注入（测试稳定）。"""
    return ModelCall(
        ts=ts or now_ts(),
        model=model,
        prompt_version=prompt_version,
        block_ids=list(block_ids),
        latency_ms=latency_ms,
        tokens=tokens,
        result_hash=result_hash(raw_response),
        tolerant_level=tolerant_level,
    )


def write_jsonl(path: Path, calls: Iterable[ModelCall]) -> int:
    """把调用元数据追加写入 JSONL，返回写入条数。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("a", encoding="utf-8") as handle:
        for call in calls:
            handle.write(json.dumps(call.as_dict(), ensure_ascii=False) + "\n")
            count += 1
    return count


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    """读回 JSONL（审计核对用）。"""
    if not path.exists():
        return []
    rows: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def payload_model_calls(calls: Iterable[ModelCall]) -> List[Dict[str, object]]:
    """出站载荷 model_calls[]：七项 + tolerant_level，与 spec.md 对齐。"""
    return [call.as_dict() for call in calls]
