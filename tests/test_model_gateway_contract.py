"""任务 9：ModelGateway 协议面。

配置缺失退出 + schema 校验通过 / 不通过三类用例；缺凭据退出码非 0；
schema 不通过时不出值；业务层源码无厂商 SDK import。
"""

from __future__ import annotations

import json

import pytest

from report_lookup.config import MissingCredential, Settings
from report_lookup.model.errors import ModelCallError
from report_lookup.model.gateway import ModelGateway
from tests.fakes.openai_server import FakeOpenAIServer

GOOD_SETTINGS = Settings(
    model_base_url="http://fake.local/v1",
    model_api_key="test-key",
    model_name="qwen-max",
    model_timeout=5.0,
)


def _content_response(content: str) -> str:
    return json.dumps({"choices": [{"message": {"content": content}}]}, ensure_ascii=False)


def test_missing_credentials_raises() -> None:
    gw = ModelGateway(settings=Settings(), transport=FakeOpenAIServer())
    with pytest.raises(MissingCredential) as exc:
        gw.call([{"role": "user", "content": "hi"}])
    assert "model_base_url" in str(exc.value)


def test_build_body_has_required_structure() -> None:
    gw = ModelGateway(settings=GOOD_SETTINGS, transport=FakeOpenAIServer())
    body = gw.build_body([{"role": "user", "content": "x"}], prompt_version="v1")
    assert body["temperature"] == 0
    assert body["response_format"] == {"type": "json_object"}
    assert body["metadata"]["prompt_version"] == "v1"


def test_schema_valid_returns_fields() -> None:
    content = json.dumps({"fields": [{"name": "外院结论", "value": "正常"}]}, ensure_ascii=False)
    gw = ModelGateway(settings=GOOD_SETTINGS, transport=lambda *a, **k: _content_response(content))
    result = gw.call([{"role": "user", "content": "x"}], prompt_version="v1")
    assert result.payload["fields"][0]["name"] == "外院结论"
    assert result.call.prompt_version == "v1"


def test_schema_invalid_no_value() -> None:
    content = json.dumps({"fields": [{"value": "无字段名"}]}, ensure_ascii=False)
    gw = ModelGateway(settings=GOOD_SETTINGS, transport=lambda *a, **k: _content_response(content))
    with pytest.raises(ModelCallError) as exc:
        gw.call([{"role": "user", "content": "x"}])
    assert exc.value.code == "SCHEMA_INVALID"


def test_extra_fields_ignored_and_cleaned() -> None:
    content = json.dumps(
        {"fields": [{"name": "A", "value": "1", "evil": "drop"}], "prompt_version": "v2"},
        ensure_ascii=False,
    )
    gw = ModelGateway(settings=GOOD_SETTINGS, transport=lambda *a, **k: _content_response(content))
    result = gw.call([{"role": "user", "content": "x"}])
    assert "evil" not in result.payload["fields"][0]
