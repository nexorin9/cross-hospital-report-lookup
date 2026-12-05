"""任务 40：可审计调用元数据。

model_calls.jsonl 每条含七项元数据；回写载荷含 model_calls[] 且字段与 spec.md 一致。
"""

from __future__ import annotations

import json

from report_lookup.model import audit


def test_make_call_has_seven_fields() -> None:
    call = audit.make_call(
        model="qwen-max",
        prompt_version="v1.0.0",
        block_ids=["b0001", "b0002"],
        latency_ms=123,
        tokens=45,
        raw_response='{"fields":[]}',
        ts="2026-11-18T00:00:00+00:00",
    )
    data = call.as_dict()
    for key in ("ts", "model", "prompt_version", "block_ids", "latency_ms", "tokens", "result_hash"):
        assert key in data, "缺少元数据 %s" % key
    assert data["result_hash"] == audit.result_hash('{"fields":[]}')
    assert data["tolerant_level"] == "strict"


def test_result_hash_is_stable() -> None:
    assert audit.result_hash("abc") == audit.result_hash("abc")
    assert audit.result_hash("abc") != audit.result_hash("abd")


def test_write_read_jsonl(tmp_path) -> None:
    path = tmp_path / "runs" / "run-1" / "model_calls.jsonl"
    call = audit.make_call("m", "v1", ["b"], 1, 1, "x", ts="t")
    assert audit.write_jsonl(path, [call, call]) == 2
    rows = audit.read_jsonl(path)
    assert len(rows) == 2
    assert rows[0]["model"] == "m"


def test_payload_model_calls_matches_spec() -> None:
    call = audit.make_call("m", "v1.0.0", ["b0001"], 10, 5, "resp", ts="t")
    payload = audit.payload_model_calls([call])
    assert len(payload) == 1
    spec_fields = {"ts", "model", "prompt_version", "block_ids", "latency_ms", "tokens", "result_hash"}
    assert spec_fields.issubset(set(payload[0].keys()))
    assert json.loads(json.dumps(payload, ensure_ascii=False))[0]["model"] == "m"
