"""任务 12：出站请求字段与头部断言。"""
import json
from report_lookup.config import Settings
from report_lookup.models import ReportDocument, Field, Citation, Rejected, ModelCall
from report_lookup.publish.client import PublishClient, build_payload

def _doc():
    f = Field("R1","外院结论","血常规正常",citation=Citation("r.pdf",1,"text","b0001","诊断意见: 血常规正常"))
    return ReportDocument("R1",source_sha256="abc",fields=[f],rejected=[Rejected("R1","X","原因","AMBIGUOUS")],
                          model_calls=[ModelCall("t","m","v1",["b0001"],1,1,"h")],prompt_version="v1")

def test_payload_matches_spec():
    p = build_payload(_doc())
    for k in ("report_id","source_sha256","parse_status","fields","rejected","model_calls","prompt_version"):
        assert k in p
    assert p["fields"][0]["citation"]["block_id"]=="b0001"

def test_headers_and_409_noop():
    captured={}
    def post(url, headers, body, timeout):
        captured.update(url=url,headers=headers,body=body)
        return 409, '{"accepted":true,"extraction_id":"E1"}'
    c = PublishClient("http://p","tok",http_post=post)
    r = c.submit(_doc(),"abc","m","v1")
    assert r["noop"] is True and r["extraction_id"]=="E1"
    assert "Idempotency-Key" in captured["headers"]
    assert captured["headers"]["Authorization"]=="Bearer tok"
    assert "/shared-reports/R1/extractions" in captured["url"]

def test_409_not_counted_as_write_error():
    c = PublishClient("http://p","tok",http_post=lambda *a:(409,'{"extraction_id":"E"}'))
    r = c.submit(_doc(),"abc","m","v1")
    assert r["accepted"] is True
