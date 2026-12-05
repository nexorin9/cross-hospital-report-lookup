"""任务 44：文件投递失败路径五类。"""
from pathlib import Path
from report_lookup.ingest.dir_adapter import load_manifest, ManifestError, safe_display_name, decode_bytes

def test_manifest_missing_columns(tmp_path):
    (tmp_path/"manifest.csv").write_text("report_id,file_name\nR1,r.txt\n", encoding="utf-8")
    try:
        load_manifest(tmp_path)
        assert False
    except ManifestError as e:
        assert e.code=="MANIFEST_MISSING_COLUMNS" and "org_id" in e.detail

def test_no_manifest_returns_empty(tmp_path):
    assert load_manifest(tmp_path)=={}

def test_dirty_rows_isolated(tmp_path):
    cols="report_id,org_id,org_name,file_name,report_kind,uploaded_at,sha256"
    (tmp_path/"manifest.csv").write_text(cols+"\n,, manure,,r.txt,txt,t,a\nR1,O1,X,good.txt,txt,t,abc\n", encoding="utf-8")
    m = load_manifest(tmp_path)
    assert "good.txt" in m

def test_gbk_filename_no_crash():
    assert safe_display_name("鄞州鄞江社区卫生服务中心.txt").endswith(".txt")

def test_gbk_content_decode():
    assert decode_bytes("血常规".encode("gb18030"))=="血常规"
