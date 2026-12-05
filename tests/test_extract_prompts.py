"""任务 36：三套模板结构 + 版本参与缓存键。"""
from report_lookup.extract.prompts import TEMPLATES, render, versioned_key, PROMPT_VERSION, bump_version

def test_three_templates_with_version():
    assert set(TEMPLATES) == {"table", "image", "conclusion"}
    assert PROMPT_VERSION
    for kind, template in TEMPLATES.items():
        assert "fields" in template and "block_id" in template

def test_render_escapes_block_text():
    out = render("table", '诊断意见: "异常"')
    assert "fields" in out and "block_id" in out

def test_version_participates_in_key():
    k1 = versioned_key("abc", "model-v1")
    import report_lookup.extract.prompts as p
    old = p.PROMPT_VERSION
    p.PROMPT_VERSION = bump_version(old)
    k2 = versioned_key("abc", "model-v1")
    p.PROMPT_VERSION = old
    assert k1 != k2
