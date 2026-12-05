"""任务 28：版式伪影剔除。

重复页眉页脚 / 页码伪影 / 中文断句三类用例；伪影块被排除出候选；中文断句结果稳定。
"""

from __future__ import annotations

from report_lookup.parse.artifact import (
    filter_artifacts,
    is_page_number,
    repeated_lines,
    split_chinese_sentences,
)
from report_lookup.parse.blocks import separate_content_with_page_map

PAGED = """<<PAGE 1>>
XX社区卫生服务中心检验报告
诊断意见: 血常规未见异常
第 1 页 共 3 页
<<PAGE 2>>
XX社区卫生服务中心检验报告
诊断意见: 肝功能正常
第 2 页 共 3 页
<<PAGE 3>>
XX社区卫生服务中心检验报告
诊断意见: 肾功能正常
第 3 页 共 3 页
"""


def test_page_number_detection() -> None:
    assert is_page_number("第 1 页 共 3 页")
    assert is_page_number("- 3 -")
    assert is_page_number("Page 2/5")
    assert not is_page_number("诊断意见: 正常")


def test_repeated_header_footer_detected() -> None:
    blocks, _ = separate_content_with_page_map(PAGED)
    repeated = repeated_lines(blocks)
    assert any("社区卫生服务中心" in line for line in repeated)


def test_filter_artifacts_removes_page_numbers() -> None:
    blocks, _ = separate_content_with_page_map(PAGED)
    kept, artifacts = filter_artifacts(blocks)
    all_text = "\n".join(b.text for b in kept)
    assert "第 1 页" not in all_text
    assert "血常规未见异常" in all_text
    assert artifacts, "应剔出至少页码伪影块"


def test_chinese_sentence_split_stable() -> None:
    text = "所见: 右肺见小结节。诊断意见: 建议随访；未见异常。"
    r1 = split_chinese_sentences(text)
    r2 = split_chinese_sentences(text)
    assert r1 == r2
    assert len(r1) >= 3


def test_long_no_punctuation_split_by_length() -> None:
    text = "甲" * 200
    parts = split_chinese_sentences(text, max_len=80)
    assert len(parts) == 3
    assert all(len(p) <= 80 for p in parts)
