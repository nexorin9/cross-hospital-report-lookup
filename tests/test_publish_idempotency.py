"""任务 52：幂等抑制专项（同键二次提交外发计数不增）。"""
from report_lookup.publish.idempotency import IdempotencyGuard, idempotency_key
from report_lookup.publish.client import PublishClient
from report_lookup.models import ReportDocument, Field


def _doc():
    return ReportDocument("R1", source_sha256="abc",
                          fields=[Field("R1", "外院结论", "正常", status="confirmed")])


def test_second_submit_no_outbound_increase():
    calls = {"n": 0}

    def post(*args):
        calls["n"] += 1
        return 200, '{"accepted":true,"extraction_id":"E1"}'

    client = PublishClient("http://p", "t", http_post=post)
    key = idempotency_key("abc", "m", "v1")

    guard = IdempotencyGuard()
    noop1, _ = guard.submit(key, "E1")
    client.submit(_doc(), "abc", "m", "v1") if not noop1 else None
    noop2, eid = guard.submit(key, "E1")
    if not noop2:
        client.submit(_doc(), "abc", "m", "v1")

    assert noop2 is True, "同键二次提交应 no-op"
    assert calls["n"] == 1, "外发计数不得增加到 2"


def test_key_changes_with_prompt_version():
    k1 = idempotency_key("abc", "m", "v1")
    k2 = idempotency_key("abc", "m", "v2")
    assert k1 != k2


def test_409_is_noop_in_client():
    calls = {"n": 0}

    def post(*args):
        calls["n"] += 1
        return 409, '{"extraction_id":"E1"}'

    client = PublishClient("http://p", "t", http_post=post)
    result = client.submit(_doc(), "abc", "m", "v1")
    assert result["noop"] is True and result["accepted"] is True
