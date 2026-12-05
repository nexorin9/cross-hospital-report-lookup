"""任务 21：过度检查四类用例。"""
from report_lookup.verify.overcheck import check_overcheck, normalize_name, assert_no_advice

class FakeCit:
    def as_dict(self): return {"page": 1}

def test_hit_with_basis():
    hits, _ = check_overcheck([("血常规(五分类)", "R1", FakeCit())], ["血常规"])
    assert len(hits) == 1
    assert "国务院令第735号" in hits[0].basis

def test_no_hit():
    hits, _ = check_overcheck([("血常规", "R1", FakeCit())], ["胸部CT"])
    assert hits == []

def test_synonym_hit():
    hits, _ = check_overcheck([("空腹血糖测定", "R1", FakeCit())], ["空腹血糖"])
    assert len(hits) == 1

def test_negation_no_hit():
    hits, _ = check_overcheck([("左侧膝关节CT(不同部位)", "R1", FakeCit())], ["胸部CT"])
    assert hits == []

def test_no_advice_assertion():
    hits, _ = check_overcheck([("血常规", "R1", FakeCit())], ["血常规"])
    assert assert_no_advice(hits) is True
