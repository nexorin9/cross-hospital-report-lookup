"""幂等键与幂等抑制（任务 12 / 52）。

幂等键 sha256(source_sha256|model|prompt_version)；同键重复提交不产生第二份记录
（平台 409 视为幂等 no-op）；同键二次提交直接 no-op，不重复外发。
"""

from __future__ import annotations

import hashlib
from typing import Dict, Set


def idempotency_key(source_sha256: str, model: str, prompt_version: str) -> str:
    raw = "%s|%s|%s" % (source_sha256, model, prompt_version)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class IdempotencyGuard:
    """跟踪已提交键；同键二次提交返回 no-op。"""

    def __init__(self) -> None:
        self.submitted: Dict[str, str] = {}  # key -> extraction_id

    def check(self, key: str) -> tuple:
        """返回 (是否 no-op, extraction_id)。"""
        if key in self.submitted:
            return True, self.submitted[key]
        return False, ""

    def record(self, key: str, extraction_id: str) -> None:
        self.submitted[key] = extraction_id

    def submit(self, key: str, extraction_id: str) -> tuple:
        """幂等提交：已提交过则不外发（no-op=True），否则记录。"""
        noop, existing = self.check(key)
        if noop:
            return True, existing
        self.record(key, extraction_id)
        return False, extraction_id
