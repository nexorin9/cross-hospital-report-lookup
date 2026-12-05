"""任务 10：三 adapter 成功路径，产出同构 ReportDocument。"""
from report_lookup.config import Settings
from report_lookup.ingest import api_adapter, view_adapter
from report_lookup.ingest.dir_adapter import build_document, ScannedFile, scan_directory
from pathlib import Path

ITEM = {"report_id":"R1","org_id":"O1","org_name":"X医院","file_name":"r.txt",
        "file_url":"/f/r.txt","report_kind":"txt","uploaded_at":"2026-09-14","sha256":"abc"}

def test_api_happy():
    s = Settings(region_platform_base_url="http://p", region_platform_token="t")
    docs, meta = api_adapter.fetch_api(s, http_get=lambda *a: '{"items":['+__import__("json").dumps(ITEM)+'],"next_cursor":null}')
    assert len(docs)==1 and docs[0].report_id=="R1" and meta["incomplete"] is False

def test_view_happy():
    cols = list(view_adapter.EXPECTED_COLUMNS)
    row = ["R1","O1","X医院","/f/r.pdf","r.pdf","pdf","2026-09-14","abc"]
    docs, meta = view_adapter.fetch_view("dsn://x", query=lambda dsn: (cols,[row]))
    assert len(docs)==1 and docs[0].report_id=="R1"

def test_dir_happy(tmp_path):
    p = tmp_path/"r.txt"; p.write_text("诊断意见: 正常", encoding="utf-8")
    s = ScannedFile(p, "r.txt", ".txt", "abc", 10)
    doc = build_document(s)
    assert doc.link_status=="unlinked" and doc.source_sha256=="abc"
