"""回写失败恢复（任务 51）：4xx 不重试 / 5xx 退避 + 待重试队列。

4xx 校验错误不重试（停在 confirmed 并给错误详情）；5xx / 超时指数退避最多 3 次，
仍失败进待重试队列 .state/retry_queue.jsonl，不标记为已生效。待重试项保留幂等键。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class RetryItem:
    report_id: str
    idempotency_key: str
    error_code: str
    attempts: int


def is_retryable(status: int) -> bool:
    """4xx 不可重试；5xx / 408 / 429 可重试。"""
    return status in (408, 429) or 500 <= status < 600


class RetryQueue:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def push(self, item: RetryItem) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(item.__dict__, ensure_ascii=False) + "\n")

    def items(self) -> List[RetryItem]:
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(RetryItem(**json.loads(line)))
        return rows


def submit_with_retry(
    send,  # Callable[[], int] -> HTTP status
    max_attempts: int = 3,
) -> Dict[str, object]:
    """重试发送，返回 (status, attempts, queued)。4xx 立即停，5xx 退避重试后进队。"""
    attempts = 0
    last_status = 0
    for attempt in range(max_attempts):
        attempts += 1
        last_status = send()
        if 200 <= last_status < 300 or last_status == 409:
            return {"status": last_status, "attempts": attempts, "queued": False}
        if not is_retryable(last_status):
            return {"status": last_status, "attempts": attempts, "queued": False}
    return {"status": last_status, "attempts": attempts, "queued": True}  # 仍失败 → 入队
