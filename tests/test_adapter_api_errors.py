"""任务 43：正式接口失败路径四类。"""
import json
from report_lookup.config import Settings
from report_lookup.ingest.api_adapter import fetch_api

S = Settings(region_platform_base_url="http://p", region_platform_token="t")

def test_timeout():
    def boom(*a): raise TimeoutError("timeout")
    _, meta = fetch_api(S, http_get=boom)
    assert meta["error_code"]=="API_TIMEOUT" and meta["incomplete"]

def test_http_error():
    def boom(*a): raise ConnectionRefusedError("refused")
    _, meta = fetch_api(S, http_get=boom)
    assert meta["error_code"]=="API_CONNECTION"

def test_missing_fields():
    raw = json.dumps({"items":[{"report_id":"R1"}],"next_cursor":None})
    _, meta = fetch_api(S, http_get=lambda *a: raw)
    assert meta["error_code"]=="API_MISSING_FIELDS" and "report_id" not in meta.get("detail","") or meta["incomplete"]

def test_bad_cursor_keeps_partial():
    item = {"report_id":"R1","org_id":"O","file_name":"r","report_kind":"txt","uploaded_at":"t","sha256":"a"}
    raw = json.dumps({"items":[item],"next_cursor":"cursor1"})
    raw2 = json.dumps({"items":[item],"next_cursor":"cursor1"})
    calls = {"n":0}
    def getter(*a):
        calls["n"]+=1
        return raw if calls["n"]==1 else raw2
    docs, meta = fetch_api(S, http_get=getter)
    assert meta["error_code"]=="API_BAD_CURSOR" and meta["incomplete"]
    assert len(docs)>=1, "分页中断保留已取部分"
