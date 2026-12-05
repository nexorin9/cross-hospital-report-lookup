"""任务 33：无文本层探测三档用例。"""
from pathlib import Path
from report_lookup.parse.no_text_probe import probe

def test_scanned_pdf(tmp_path):
    p = tmp_path / "scan.pdf"
    p.write_bytes(b"%PDF-1.4\nstream\n0.9 0.9 0.9 rg\nendstream\n%%EOF")
    ok, code = probe(p)
    assert ok is False and code == "no_text_layer"

def test_blank_page(tmp_path):
    p = tmp_path / "blank.txt"
    p.write_text("   \n\t\n", encoding="utf-8")
    ok, code = probe(p)
    assert ok is False and code == "blank_page"

def test_normal_text(tmp_path):
    p = tmp_path / "normal.txt"
    p.write_text("<<PAGE 1>>\n诊断意见: 血常规正常\n", encoding="utf-8")
    ok, code = probe(p)
    assert ok is True and code == "ok"
