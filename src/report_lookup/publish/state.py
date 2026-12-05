"""状态机（任务 12）：extracted→needs_review→confirmed→written_back，另有 rejected/unavailable。

非法转换一律拒绝并写结构化错误码，不静默改状态。
"""

from __future__ import annotations

# 合法转换表
TRANSITIONS = {
    "extracted": {"needs_review"},
    "needs_review": {"confirmed", "rejected"},
    "confirmed": {"written_back", "rejected"},
    "written_back": set(),
    "rejected": set(),
    "unavailable": set(),
}

STATES = set(TRANSITIONS)


class IllegalTransition(Exception):
    def __init__(self, current: str, target: str) -> None:
        self.current = current
        self.target = target
        self.error_code = "ILLEGAL_TRANSITION"
        super().__init__("非法状态转换：%s → %s" % (current, target))


def can_transition(current: str, target: str) -> bool:
    return target in TRANSITIONS.get(current, set())


def transition(current: str, target: str) -> str:
    """校验并返回目标状态；非法则抛 IllegalTransition（状态未被改）。"""
    if not can_transition(current, target):
        raise IllegalTransition(current, target)
    return target


def assert_state(value: str) -> None:
    if value not in STATES:
        raise ValueError("未知状态：%s" % value)
