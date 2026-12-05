"""熔断器 CircuitBreaker（任务 39）。

对照参考实现 `resilience.py:229 CircuitBreaker`：连续失败达阈值 → 打开，
熔断期间调用方直接判 unavailable（不产出字段、不发起回写）；恢复窗口到点后半开，
半开探测成功则闭合，失败则继续打开。时钟可注入（测试用假时钟）。
"""

from __future__ import annotations

import time
from typing import Callable, Optional


class CircuitOpen(Exception):
    """熔断打开时的调用异常，携带稳定错误码 unavailable。"""

    def __init__(self, detail: str = "熔断打开") -> None:
        self.code = "unavailable"
        super().__init__(detail)


class CircuitBreaker:
    """三态熔断：closed → open → half_open → closed。"""

    def __init__(
        self,
        threshold: int = 3,
        recovery_seconds: float = 30.0,
        clock: Optional[Callable[[], float]] = None,
    ) -> None:
        self.threshold = max(1, threshold)
        self.recovery_seconds = recovery_seconds
        self.clock = clock or time.monotonic
        self.state = "closed"
        self.failures = 0
        self.opened_at = 0.0
        self.half_open_in_flight = False

    def allow(self) -> bool:
        """是否允许本次调用。打开且恢复窗口未到 → 拒绝；到点 → 转半开放行一次。"""
        if self.state == "closed":
            return True
        if self.state == "open":
            if self.clock() - self.opened_at >= self.recovery_seconds:
                self.state = "half_open"
                self.half_open_in_flight = True
                return True
            return False
        # half_open：只放行一次探测
        if self.half_open_in_flight:
            return False
        self.half_open_in_flight = True
        return True

    def check(self) -> None:
        """熔断检查：不允许则抛 CircuitOpen（业务层据此判 unavailable）。"""
        if not self.allow():
            raise CircuitOpen("熔断打开：熔断期间不产出字段、不发起回写")

    def record_success(self) -> None:
        """调用成功：闭合熔断器，清零失败计数。"""
        self.state = "closed"
        self.failures = 0
        self.half_open_in_flight = False

    def record_failure(self) -> None:
        """调用失败：累计失败；达阈值打开；半开失败也打开。"""
        self.half_open_in_flight = False
        if self.state == "half_open":
            self.state = "open"
            self.opened_at = self.clock()
            self.failures = self.threshold
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self.state = "open"
            self.opened_at = self.clock()

    def as_dict(self) -> dict:
        return {"state": self.state, "failures": self.failures}
