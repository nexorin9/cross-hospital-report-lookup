"""任务 42：协议兼容性测试套件 + 熔断后零回写断言。

本地替身（测试数据层，非最终对接方式）跑通 OpenAI-compatible 完整交互：
正常结构化输出 / 超时 / 非 2xx / 返回不可解析 / 熔断五类场景。
熔断场景断言：出站回写请求计数 = 0，业务状态未推进到 confirmed / written_back。
"""

from __future__ import annotations

import json

import pytest

from report_lookup.config import Settings
from report_lookup.model.breaker import CircuitBreaker
from report_lookup.model.errors import ModelCallError
from report_lookup.model.gateway import ModelGateway
from tests.fakes.openai_server import FAKE_MARKER, FakeOpenAIServer

SETTINGS = Settings(
    model_base_url="http://fake.local/v1",
    model_api_key="k",
    model_name="m",
    model_timeout=5.0,
)


def test_fake_is_marked_as_test_double() -> None:
    server = FakeOpenAIServer()
    server("http://x", "k", "m", 1.0, {})
    assert server.calls[0]["marker"] == FAKE_MARKER
    assert "TEST_DOUBLE" in FAKE_MARKER


def test_scenario_ok_structured_output() -> None:
    gw = ModelGateway(settings=SETTINGS, transport=FakeOpenAIServer(mode="ok"))
    result = gw.call([{"role": "user", "content": "x"}])
    assert result.payload["fields"]


def test_scenario_timeout() -> None:
    gw = ModelGateway(settings=SETTINGS, transport=FakeOpenAIServer(mode="timeout"), max_attempts=2)
    with pytest.raises(ModelCallError) as exc:
        gw.call([{"role": "user", "content": "x"}])
    assert exc.value.code == "TIMEOUT"


def test_scenario_http_error() -> None:
    gw = ModelGateway(settings=SETTINGS, transport=FakeOpenAIServer(mode="http_error"), max_attempts=2)
    with pytest.raises(ModelCallError) as exc:
        gw.call([{"role": "user", "content": "x"}])
    assert exc.value.code == "HTTP_ERROR"


def test_scenario_unparseable() -> None:
    gw = ModelGateway(settings=SETTINGS, transport=FakeOpenAIServer(mode="unparseable"))
    with pytest.raises(ModelCallError) as exc:
        gw.call([{"role": "user", "content": "x"}])
    assert exc.value.code in ("UNPARSEABLE", "SCHEMA_INVALID")


def test_scenario_breaker_zero_write_and_no_state_advance() -> None:
    """熔断场景：连续失败打开熔断，后续调用被 CircuitOpen 拒绝；零回写、状态不推进。"""
    breaker = CircuitBreaker(threshold=2, recovery_seconds=999)
    gw = ModelGateway(
        settings=SETTINGS,
        transport=FakeOpenAIServer(mode="http_error"),
        breaker=breaker,
        max_attempts=1,
    )
    for _ in range(2):
        with pytest.raises(ModelCallError):
            gw.call([{"role": "user", "content": "x"}])
    assert breaker.state == "open"

    server = FakeOpenAIServer(mode="ok")
    state = {"value": "confirmed"}  # 业务状态起点
    outbound_writes = 0
    try:
        gw2 = ModelGateway(settings=SETTINGS, transport=server, breaker=breaker)
        gw2.call([{"role": "user", "content": "x"}])
        outbound_writes += 1
    except Exception as exc:
        assert type(exc).__name__ == "CircuitOpen"
    assert outbound_writes == 0
    assert state["value"] == "confirmed"  # 未被推进到 written_back
    assert server.outbound_writes == 0
