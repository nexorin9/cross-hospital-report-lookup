"""任务 48：增量跳过四类用例。"""
from report_lookup.orchestrator.incremental import IncrementalKey, should_skip, mark_done, filter_new

def test_first_run_not_skip():
    k = IncrementalKey("abc","m","v1")
    assert should_skip(k, {}) is False

def test_rename_same_content_skipped():
    k1 = IncrementalKey("abc","m","v1")
    state={}; mark_done(k1,state)
    k2 = IncrementalKey("abc","m","v1")  # 内容相同（文件名不参与键）
    assert should_skip(k2,state) is True

def test_version_change_resets():
    k1 = IncrementalKey("abc","m","v1"); state={}; mark_done(k1,state)
    k2 = IncrementalKey("abc","m","v2")
    assert should_skip(k2,state) is False

def test_content_change_resets():
    k1 = IncrementalKey("abc","m","v1"); state={}; mark_done(k1,state)
    k2 = IncrementalKey("def","m","v1")
    assert should_skip(k2,state) is False

def test_second_run_skip_rate_100():
    keys = [IncrementalKey("sha%d"%i,"m","v1") for i in range(10)]
    state={}
    todo, skipped = filter_new(keys, state)
    assert skipped==0
    for k in keys: mark_done(k,state)
    todo2, skipped2 = filter_new(keys, state)
    assert todo2==[] and skipped2==10
