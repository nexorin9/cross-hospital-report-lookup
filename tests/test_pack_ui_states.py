"""任务 53：导出包 UI 三态（加载/空/错）+ 令牌先行 + reduced-motion。"""
from pathlib import Path
from report_lookup.pack.html_pack import sample_batch, render_pack
from report_lookup.pack.theme import load_styles

ROOT = Path(__file__).resolve().parents[1]

def test_three_states_visible():
    html = render_pack(sample_batch(file_count=3))
    assert "加载" in html and "空态" in html and "错态" in html
    assert "error-code" in html and "skeleton" in html

def test_focus_visible_and_reduced_motion():
    styles = load_styles()
    assert ":focus-visible" in styles
    assert "prefers-reduced-motion" in styles

def test_tokens_no_bare_hex():
    import re
    tokens = (ROOT/"assets"/"tokens.css").read_text(encoding="utf-8")
    pack = (ROOT/"assets"/"pack.css").read_text(encoding="utf-8")
    # 组件层只用 var(--token)，无裸 hex
    assert re.search(r"#[0-9a-fA-F]{6}", pack) is None
    assert "var(--" in pack

def test_responsive_breakpoints():
    pack = (ROOT/"assets"/"pack.css").read_text(encoding="utf-8")
    for width in ("1024", "768", "390"):
        assert width in pack

def test_no_emoji_icons():
    import re
    html = render_pack(sample_batch(file_count=1))
    emoji = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF]")
    assert emoji.search(html) is None
