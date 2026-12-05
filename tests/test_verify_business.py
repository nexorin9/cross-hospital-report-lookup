"""任务 20：业务一致性三档用例。"""
from report_lookup.verify.business import check, PatientInfo

def test_consistent():
    v = check({"sex": "男", "min_age": 18}, PatientInfo("男", 45))
    assert v.status == "consistent"

def test_conflict_with_basis():
    v = check({"sex": "男"}, PatientInfo("女", 45))
    assert v.status == "conflict" and v.error_code == "BIZ_SEX_CONFLICT"
    assert "医保发〔2019〕55号" in v.basis

def test_pending_missing_field():
    v = check({"sex": "男", "min_age": 18}, PatientInfo("", None))
    assert v.status == "pending"
    assert v.status != "consistent"
