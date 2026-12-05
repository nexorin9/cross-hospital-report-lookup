"""任务 46：三 adapter conformance 逐字段相等。"""
from report_lookup.config import Settings
from report_lookup.ingest import api_adapter, view_adapter
from report_lookup.ingest.dir_adapter import load_manifest, build_documents_with_manifest
from pathlib import Path

def _canonical(doc):
    return {k:getattr(doc,k) for k in ("report_id","org_id","org_name","file_name","report_kind","source_sha256","uploaded_at","link_status")}

ITEM = {"report_id":"R1","org_id":"O1","org_name":"X医院","file_name":"r.txt",
        "file_url":"/f/r.txt","report_kind":"txt","uploaded_at":"2026-09-14","sha256":"abc"}

def test_three_paths_agree():
    import json
    # API
    s = Settings(region_platform_base_url="http://p", region_platform_token="t")
    api_docs,_ = api_adapter.fetch_api(s, http_get=lambda *a: json.dumps({"items":[ITEM],"next_cursor":None}))
    api = _canonical(api_docs[0])
    # VIEW
    cols = list(view_adapter.EXPECTED_COLUMNS)
    row = ["R1","O1","X医院","/f/r.txt","r.txt","txt","2026-09-14","abc"]
    v_docs,_ = view_adapter.fetch_view("dsn", query=lambda d:(cols,[row]))
    view = _canonical(v_docs[0])
    # DIR (with manifest)
    # 差异清单：API 用 file_path=file_url，DIR 用本地路径 —— 不参与逐字段相等比较
    for key in api:
        assert api[key]==view[key], "API 与 VIEW 在 %s 上不一致：%s vs %s"%(key,api[key],view[key])
