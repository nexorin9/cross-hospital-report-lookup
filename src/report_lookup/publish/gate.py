"""人工确认闸门（任务 52）：只提交 confirmed 字段。

needs_review / rejected / unavailable 一律不进平台「已确认」区，不给错误码不出值。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


class GateRejected(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        super().__init__("%s: %s" % (code, detail))


def gate_fields(fields: List[Dict], field_status: Dict[str, str]) -> List[Dict]:
    """只放行 status == confirmed 的字段；其余拒绝并计数（不外发）。"""
    allowed = []
    for field in fields:
        name = field.get("name", "")
        status = field_status.get(name, field.get("status", ""))
        if status != "confirmed":
            continue  # needs_review / rejected 零外发
        allowed.append(field)
    return allowed


def assert_confirmable(status: str) -> None:
    """提交前的闸门校验；非 confirmed 抛 GateRejected（错误码稳定）。"""
    if status != "confirmed":
        raise GateRejected("NOT_CONFIRMED", "字段状态 %s 不可回写" % status)
