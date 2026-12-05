"""任务 49：缓存命中/未命中/版本变化 + manifest 字段。"""
from report_lookup.orchestrator.cache import ResultCache, cache_key
from report_lookup.orchestrator.incremental import IncrementalKey
from report_lookup.orchestrator.manifest import RunManifest, FileRecord

def test_cache_hit_miss(tmp_path):
    c = ResultCache(tmp_path/"cache")
    k = IncrementalKey("abc","m","v1")
    assert c.get(k) is None
    c.put(k, {"fields":[{"name":"A"}]})
    assert c.get(k) is not None

def test_version_change_misses(tmp_path):
    c = ResultCache(tmp_path/"cache")
    c.put(IncrementalKey("abc","m","v1"), {"v":1})
    assert c.get(IncrementalKey("abc","m","v2")) is None

def test_clear_then_reproducible(tmp_path):
    c = ResultCache(tmp_path/"cache")
    k = IncrementalKey("abc","m","v1")
    c.put(k, {"v":1}); c.clear()
    assert c.get(k) is None
    c.put(k, {"v":1})
    assert c.get(k)=={"v":1}

def test_manifest_fields(tmp_path):
    m = RunManifest("run1", [FileRecord("R1","r.pdf","success",elapsed_ms=12,model_calls=2,basis=["B1"],result_hash="h")])
    p = m.save(tmp_path)
    loaded = RunManifest.load(tmp_path,"run1")
    r = loaded.records[0]
    for k in ("status","elapsed_ms","error_code","model_calls","basis","result_hash","retries"):
        assert hasattr(r,k)
