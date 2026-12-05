"""任务 6：脱敏遮蔽层各类明细用例 + 产物 grep 无残留。"""
from report_lookup.redact.mask import mask_text, looks_like_patient_detail, redaction_manifest, PLACEHOLDER

SAMPLE = """姓名: 张三丰 住院号: AB1234567 门诊号: M9988776
身份证号: 110101199001011234 手机: 13812345678
住址: 北京市海淀区中关村大街1号楼3单元
诊断意见: 血常规未见异常
"""

def test_masks_all_kinds():
    r = mask_text(SAMPLE)
    assert r.total >= 6
    for kind in ("姓名", "住院号", "门诊号", "身份证", "手机号", "住址"):
        assert kind in r.counts, "未遮蔽 %s" % kind

def test_no_patient_detail_residual():
    r = mask_text(SAMPLE)
    assert not looks_like_patient_detail(r.text)

def test_raw_detail_detected():
    assert looks_like_patient_detail(SAMPLE)

def test_manifest_has_no_raw_text():
    r = mask_text(SAMPLE)
    m = redaction_manifest(r.counts)
    assert m["redaction_total"] >= 6
    assert "张三丰" not in str(m)
    assert "110101199001011234" not in str(m)

def test_placeholder_present():
    assert PLACEHOLDER in mask_text(SAMPLE).text
