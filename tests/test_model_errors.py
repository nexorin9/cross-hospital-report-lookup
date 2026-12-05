"""任务 38：模型调用错误语义映射。

五类错误码各有用例 + 映射表完整性断言；业务层断言不出现厂商异常类型。
"""

from __future__ import annotations

import json
import urllib.error

from report_lookup.model import errors
from report_lookup.model.errors import (
    ERROR_TABLE,
    ModelCallError,
    from_http_status,
    map_exception,
)


def test_error_table_complete() -> None:
    for code in ("TIMEOUT", "CONNECTION_REFUSED", "HTTP_ERROR", "UNPARSEABLE", "SCHEMA_INVALID"):
        assert code in ERROR_TABLE
        spec = ERROR_TABLE[code]
        assert spec.message
        assert isinstance(spec.retryable, bool)
    assert errors.all_codes() == ERROR_TABLE


def test_timeout_mapping() -> None:
    err = map_exception(TimeoutError("deadline exceeded"))
    assert err.code == "TIMEOUT"
    assert err.retryable is True


def test_connection_refused_mapping() -> None:
    err = map_exception(ConnectionRefusedError("refused"))
    assert err.code == "CONNECTION_REFUSED"
    assert err.retryable is True


def test_http_error_mapping() -> None:
    err = from_http_status(400, "bad request")
    assert err.code == "HTTP_ERROR"
    assert err.retryable is False
    err5 = from_http_status(503, "unavailable")
    assert err5.retryable is True


def test_unparseable_mapping() -> None:
    err = map_exception(ValueError("not json"))
    assert err.code == "UNPARSEABLE"
    assert err.retryable is False


def test_business_layer_uses_error_code_not_sdk_exceptions() -> None:
    """业务层只看错误码；网关源码不得 import 厂商 SDK 类型。"""
    import inspect

    import report_lookup.model.gateway as gw

    source = inspect.getsource(gw)
    for sdk in ("import openai", "from openai", "import anthropic", "from anthropic", "import zhipuai"):
        assert sdk not in source, "业务层不应 import 厂商 SDK: %s" % sdk
    err = ModelCallError("SCHEMA_INVALID", "no name")
    assert err.code == "SCHEMA_INVALID"
