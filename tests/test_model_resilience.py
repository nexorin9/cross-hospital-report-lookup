"""任务 39：退避次数与熔断三态。

退避次数上限可断言；熔断打开后零字段产出且零回写请求；半开恢复。
"""

from __future__ import annotations

from report_lookup.model.breaker import CircuitBreaker, CircuitOpen
from report_lookup.model.errors import ModelCallError
from report_lookup.model.retry import backoff_delay, retry_sync


def test_backoff_is_exponential_and_capped() -> None:
    d0 = backoff_delay(0, base=0.01, cap=1.0)
    d1 = backoff_delay(1, base=0.01, cap=1.0)
    d2 = backoff_delay(2, base=0.01, cap=1.0)
    assert d1 == d0 * 2
    assert d2 == d1 * 2
    assert backoff_delay(20, base=0.01, cap=1.0) == 1.0


def test_retry_stops_at_max_attempts() -> None:
    calls = {"n": 0}
    sleeps: list = []

    def flaky() -> str:
        calls["n"] += 1
        raise ModelCallError("CONNECTION_REFUSED", "transient")

    result, attempts, error = retry_sync(flaky, max_attempts=3, sleeper=sleeps.append)
    assert result is None
    assert attempts == 3
    assert error is not None
    assert len(sleeps) == 2  # 3 次调用，2 次退避


def test_non_retryable_stops_immediately() -> None:
    calls = {"n": 0}

    def bad() -> str:
        calls["n"] += 1
        raise ModelCallError("HTTP_ERROR", "400")

    result, attempts, error = retry_sync(bad, max_attempts=3)
    assert attempts == 1
    assert error.code == "HTTP_ERROR"


def test_breaker_opens_at_threshold() -> None:
    clock = {"t": 0.0}
    breaker = CircuitBreaker(threshold=3, recovery_seconds=10.0, clock=lambda: clock["t"])
    for _ in range(3):
        breaker.record_failure()
    assert breaker.state == "open"
    try:
        breaker.check()
        assert False, "熔断打开应抛 CircuitOpen"
    except CircuitOpen as exc:
        assert exc.code == "unavailable"


def test_breaker_half_open_recovery() -> None:
    clock = {"t": 0.0}
    breaker = CircuitBreaker(threshold=2, recovery_seconds=10.0, clock=lambda: clock["t"])
    breaker.record_failure()
    breaker.record_failure()
    assert breaker.state == "open"
    clock["t"] = 11.0
    assert breaker.allow() is True      # 到点转半开
    assert breaker.state == "half_open"
    assert breaker.allow() is False     # 半开只放行一次
    breaker.record_success()
    assert breaker.state == "closed"
    assert breaker.failures == 0


def test_breaker_open_zero_write_zero_field() -> None:
    """熔断打开 → 调用方 CircuitOpen，业务层不产出字段、不回写。"""
    breaker = CircuitBreaker(threshold=1, clock=lambda: 0.0)
    breaker.record_failure()
    outbound_writes = 0
    fields_produced = 0
    try:
        breaker.check()
        fields_produced += 1
        outbound_writes += 1
    except CircuitOpen:
        pass
    assert fields_produced == 0
    assert outbound_writes == 0
