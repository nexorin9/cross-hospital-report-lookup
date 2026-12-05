"""任务 35：图像块所见三类用例。"""
from report_lookup.parse.blocks import Block
from report_lookup.extract.image_findings import extract_image_findings
from report_lookup.model.audit import make_call

def _image_block(text="<<IMAGE 超声截图>>"):
    return Block("b0001", 1, "image", text, 0, len(text))

def test_with_image():
    def fake(prompt, version):
        return {"fields": [{"name": "图像所见", "value": "胆囊壁毛糙"}]}, make_call("m", version, ["b0001"], 1, 1, "x", ts="t")
    r = extract_image_findings([_image_block()], fake)
    assert len(r.fields) == 1 and r.fields[0].value == "胆囊壁毛糙"
    assert r.fields[0].citation.block_id == "b0001"

def test_no_image_no_field():
    r = extract_image_findings([], lambda *a: ({}, None))
    assert r.fields == []

def test_model_unavailable():
    def boom(prompt, version):
        raise RuntimeError("down")
    r = extract_image_findings([_image_block()], boom)
    assert r.fields == [] and r.error_code == "unavailable"

def test_no_advice_in_output():
    def fake(prompt, version):
        return {"fields": [{"name": "图像所见", "value": "建议手术治疗"}]}, make_call("m", version, [], 1, 1, "x", ts="t")
    r = extract_image_findings([_image_block()], fake)
    assert r.fields == [], "含建议语义的输出应被过滤"
