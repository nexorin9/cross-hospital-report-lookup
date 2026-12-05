"""任务 18：字典映射层四类用例。"""
import json
from pathlib import Path
from report_lookup.verify.dictionary import DictionaryStore, DictionaryEntry

def test_hit():
    s = DictionaryStore()
    v = s.lookup("A01001")
    assert v.hit == "in_dict" and v.error_code == "OK"

def test_not_found_three_tiers():
    s = DictionaryStore()
    assert s.lookup("Z99999").hit == "not_in_dict"
    assert s.lookup("D04031").hit == "deprecated"
    assert s.lookup("E05041").hit == "pending"

def test_incremental_sync():
    s = DictionaryStore()
    before = s.snapshot.count
    assert s.sync([DictionaryEntry("Z99999", "新增项")]) is True
    assert s.snapshot.count == before + 1
    assert s.lookup("Z99999").hit == "in_dict"

def test_sync_failure_keeps_old(tmp_path):
    s = DictionaryStore()
    before_sha = s.snapshot.sha256
    def bad_iter():
        raise RuntimeError("upstream down")
        yield
    assert s.sync(bad_iter()) is False
    assert s.snapshot.sha256 == before_sha
    assert s.warnings

def test_snapshot_header(tmp_path):
    s = DictionaryStore()
    p = tmp_path / "dict.json"
    s.save(p)
    data = json.loads(p.read_text(encoding='utf-8'))
    for k in ("version", "count", "sha256"):
        assert k in data["header"]
    loaded = DictionaryStore.load(p)
    assert loaded.snapshot.count == s.snapshot.count
