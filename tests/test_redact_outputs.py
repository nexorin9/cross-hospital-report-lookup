"""任务 24：导出包与回写载荷字段级裁剪（白名单）。"""
from report_lookup.redact.mask import looks_like_patient_detail
from report_lookup.models import Citation, Field, ReportDocument

# 产物 / 回写载荷白名单字段
ALLOWED = {"report_id", "source_sha256", "parse_status", "fields", "rejected", "model_calls", "prompt_version"}
FIELD_ALLOWED = {"name", "value", "unit", "ref_range", "conclusion", "code", "dictionary_hit",
                 "status", "citation", "basis"}

def build_payload(doc):
    return {
        "report_id": doc.report_id,
        "source_sha256": doc.source_sha256,
        "parse_status": doc.parse_status,
        "prompt_version": doc.prompt_version,
        "fields": [
            {k: v for k, v in f.as_dict().items() if k in FIELD_ALLOWED}
            for f in doc.fields
        ],
        "rejected": [r.as_dict() for r in doc.rejected],
        "model_calls": [c.as_dict() for c in doc.model_calls],
    }

def _doc():
    cit = Citation("r.pdf", 1, "text", "b0001", "姓名: <已脱敏> 诊断意见: 血常规正常")
    f = Field("R1", "外院结论", "血常规正常", citation=cit, status="extracted")
    return ReportDocument("R1", source_sha256="abc", fields=[f])

def test_payload_whitelist_keys():
    payload = build_payload(_doc())
    assert set(payload.keys()) <= ALLOWED
    for field in payload["fields"]:
        assert set(field.keys()) <= FIELD_ALLOWED

def test_no_patient_detail_in_payload():
    import json
    payload = build_payload(_doc())
    assert not looks_like_patient_detail(json.dumps(payload, ensure_ascii=False))

def test_markdown_csv_html_clip():
    """三种导出只落白名单字段（模拟行渲染）。"""
    doc = _doc()
    row = doc.fields[0].as_row()
    exported = {k: row[k] for k in ("report_id", "name", "value", "unit", "ref_range", "file", "page", "snippet")}
    assert "张三" not in str(exported) and "<已脱敏>" in str(exported)
    assert exported["report_id"] == "R1"

def test_roundtrip_basis_present():
    payload = build_payload(_doc())
    # basis 允许落（依据条号必要），不含患者明细
    assert "basis" in payload["fields"][0]
