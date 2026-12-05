"""任务 45：只读视图失败路径四类。"""
import pytest
from report_lookup.ingest.view_adapter import fetch_view, ViewAdapterError, EXPECTED_COLUMNS

def test_connection_failed():
    def boom(dsn): raise RuntimeError("cannot connect")
    with pytest.raises(ViewAdapterError) as e:
        fetch_view("dsn", boom)
    assert e.value.code=="VIEW_CONNECTION_FAILED"

def test_permission_denied():
    def boom(dsn): raise RuntimeError("permission denied for read-only account")
    with pytest.raises(ViewAdapterError) as e:
        fetch_view("dsn", boom)
    assert e.value.code=="VIEW_PERMISSION_DENIED"

def test_column_renamed_lists_available():
    cols = [c for c in EXPECTED_COLUMNS if c!="sha256"] + ["hash_new"]
    def q(dsn): return (cols, [])
    with pytest.raises(ViewAdapterError) as e:
        fetch_view("dsn", q)
    assert e.value.code=="VIEW_COLUMN_MISMATCH" and "hash_new" in e.value.detail

def test_non_utf8_bytes_fallback():
    from report_lookup.ingest.view_adapter import rows_to_documents
    cols = list(EXPECTED_COLUMNS)
    row = ["R1","O","医院","/f","r","pdf","t","abc".encode("gb18030")]
    docs = rows_to_documents(cols, [row])
    assert docs[0].source_sha256=="abc"
