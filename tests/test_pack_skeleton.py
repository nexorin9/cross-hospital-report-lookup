"""导出包静态 HTML 骨架的验收测试（任务 3）。

骨架阶段的验收口径：容器与状态齐备、可打开、无外链、无 emoji、
分页口径正确；业务数据由任务 13 接真实批次。
"""

from __future__ import annotations

import re

import pytest

from report_lookup.cli import main
from report_lookup.pack.html_pack import (
    PackBatch,
    PackRow,
    paginate,
    render_pack,
    sample_batch,
)
from report_lookup.pack.theme import ICON_PATHS, icon, load_styles

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F1E6-\U0001F1FF\u2B00-\u2BFF]"
)
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")


@pytest.fixture()
def batch() -> PackBatch:
    return sample_batch(file_count=3, source_dir="tests/fixtures")


@pytest.fixture()
def html(batch: PackBatch) -> str:
    return render_pack(batch)


# ------------------------------------------------------------------ 自包含

def test_html_is_self_contained(html: str) -> None:
    """导出包不连 CDN、不连本地文件：样式与图标全部内嵌。"""
    assert "<style>" in html
    assert "<script" not in html
    assert not re.search(r'(src|href)\s*=\s*"(https?:)?//', html)


def test_no_external_asset_reference_in_styles(html: str) -> None:
    assert "@import" not in html
    assert "url(" not in html


def test_html_escapes_untrusted_text() -> None:
    """文件名与片段里的尖括号必须转义，不能撑破 DOM。"""
    row = PackRow(
        report_id="r1",
        name="<script>x</script>",
        value="a & b",
        file='"><img src=x>',
        page=1,
        block_id="b1",
        snippet="<b>bold</b>",
    )
    batch = PackBatch(rows=[row], states={"success": 1})
    out = render_pack(batch)
    assert "<script>x</script>" not in out
    assert "<img src=x>" not in out
    assert "&lt;script&gt;" in out


# ------------------------------------------------------------------ 四大区块

def test_contains_four_core_sections(html: str) -> None:
    assert 'class="batch-head"' in html          # 批次头
    assert 'class="dist__bar"' in html           # 四态分布条
    assert 'class="data-table"' in html          # 字段表
    assert 'id="rejected-title"' in html         # 拒判清单区


def test_distribution_bar_shows_four_states(html: str) -> None:
    for tone in ("success", "warning", "danger", "info"):
        assert "dist__seg--%s" % tone in html
    assert "成功" in html and "跳过" in html and "失败" in html and "拒判" in html


def test_field_rows_carry_citation(html: str) -> None:
    """每个字段都带「页 · 块」锚点与原文片段。"""
    assert 'class="cite-anchor"' in html
    assert "第 2 页 · b0002" in html
    assert 'class="col-snippet"' in html


def test_table_uses_sticky_header_and_data_labels(html: str) -> None:
    """粘性表头 + data-label（390px 降级为卡片时靠它保住表头语义）。"""
    assert "position: sticky" in html
    assert html.count("data-label=") >= 10


# ------------------------------------------------------------------ 七态齐备

def test_seven_states_are_present(html: str) -> None:
    """默认 / 悬停 / 按下 / 焦点可见 / 禁用 / 加载 / 空与错。"""
    markers = {
        "焦点可见": "demo-focus",
        "禁用": "is-disabled",
        "加载": "is-loading",
        "加载骨架行": "skeleton",
        "选中": "is-selected",
        "空态": "state__title",
        "错态": "error-state",
    }
    for label, marker in markers.items():
        assert marker in html, "缺少 %s 状态的样例：%s" % (label, marker)


def test_empty_state_gives_next_action(html: str) -> None:
    """空态要给出下一步动作，不给空白页。"""
    assert "下一步" in html
    assert "shared-reports-inbox" not in html  # 空态文案不得写死院内路径


# ------------------------------------------------------------------ 图标与令牌

def test_icons_are_inline_svg_not_emoji(html: str) -> None:
    assert html.count("<svg") >= 10
    assert not EMOJI_RE.search(html)


def test_icon_helper_rejects_unknown_name() -> None:
    with pytest.raises(KeyError):
        icon("no-such-icon")
    assert set(ICON_PATHS) >= {"check", "hourglass", "circle-x", "circle-help"}


def test_component_layer_has_no_bare_colors() -> None:
    """组件层只允许 var(--token)，不得散写色值（令牌层除外）。"""
    from report_lookup.pack.theme import load_asset

    component = load_asset("pack.css")
    assert not HEX_RE.search(component)
    assert "var(--" in component


def test_styles_include_tokens_and_component_layers() -> None:
    styles = load_styles()
    assert "--color-primary" in styles
    assert ".data-table" in styles
    assert "prefers-reduced-motion" in styles
    assert ":focus-visible" in styles


def test_responsive_breakpoints_present() -> None:
    from report_lookup.pack.theme import load_asset

    component = load_asset("pack.css")
    for width in (1024, 768, 390):
        assert "@media (max-width: %dpx)" % width in component


# ------------------------------------------------------------------ 分页口径

def test_pagination_only_above_threshold() -> None:
    rows = [PackRow(report_id="r", name="n", value="v") for _ in range(250)]
    pages = paginate(rows)
    assert len(pages) == 3
    assert [len(page) for page in pages] == [100, 100, 50]

    few = rows[:10]
    assert paginate(few) == [few]


def test_pager_states_rendered(html: str) -> None:
    assert "pager__btn" in html
    assert 'aria-current="page"' in html


# ------------------------------------------------------------------ CLI 入口

def test_cli_render_writes_preview(tmp_path, batch: PackBatch) -> None:
    out = tmp_path / "preview.html"
    code = main(
        [
            "render",
            "--fixture",
            "tests/fixtures",
            "--out",
            str(out),
        ]
    )
    assert code == 0
    assert out.is_file()
    text = out.read_text(encoding="utf-8")
    assert "外院检查报告调阅包" in text
    assert text.count("<svg") >= 10


def test_cli_render_rejects_missing_fixture(tmp_path) -> None:
    code = main(
        [
            "render",
            "--fixture",
            str(tmp_path / "nope"),
            "--out",
            str(tmp_path / "x.html"),
        ]
    )
    assert code == 2
    assert not (tmp_path / "x.html").exists()


def test_sample_batch_states_are_consistent() -> None:
    batch = sample_batch(file_count=3, source_dir="tests/fixtures")
    assert sum(batch.states.values()) == 12
    assert len(batch.rows) == 10
    assert len(batch.rejected) == 3
    assert batch.rows[0].page >= 1
