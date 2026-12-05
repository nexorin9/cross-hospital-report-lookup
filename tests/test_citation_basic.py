"""任务 7：页级出处链基础。

块切分正确性 + 字段出处四元组齐全；块区间与页码映射在多页样本上逐块可复现。
"""

from __future__ import annotations

from report_lookup.parse.blocks import separate_content_with_page_map
from report_lookup.parse.citation import citation_for_block, resolve_citation
from report_lookup.parse.page_map import build_page_map, candidate_pages_for_needle

MULTI_PAGE = """<<PAGE 1>>
诊断意见: 左肺小结节
报告医师: 张某
<<PAGE 2>>
诊断意见: 血常规未见异常
"""


def test_block_split_and_page_index() -> None:
    blocks, intervals = separate_content_with_page_map(MULTI_PAGE)
    assert len(blocks) >= 2
    assert any(b.page == 1 for b in blocks)
    assert any(b.page == 2 for b in blocks)
    assert len(intervals) == len(blocks)
    for block, (start, end, page) in zip(blocks, intervals):
        assert block.start == start and block.end == end and block.page == page


def test_block_split_reproducible() -> None:
    b1, _ = separate_content_with_page_map(MULTI_PAGE)
    b2, _ = separate_content_with_page_map(MULTI_PAGE)
    assert [(b.block_id, b.page, b.text) for b in b1] == [(b.block_id, b.page, b.text) for b in b2]


def test_citation_four_tuple() -> None:
    blocks, _ = separate_content_with_page_map(MULTI_PAGE)
    block = next(b for b in blocks if "血常规" in b.text)
    cit = citation_for_block("r1.pdf", block, "血常规")
    row = cit.as_row()
    for key in ("file", "page", "block_id", "snippet"):
        assert row[key] not in (None, ""), "出处缺 %s" % key


def test_resolve_unique_and_ambiguous() -> None:
    blocks, _ = separate_content_with_page_map(MULTI_PAGE)
    cit, reason = resolve_citation("r.pdf", blocks, "血常规")
    assert reason == "ok" and cit is not None and cit.page == 2
    cit2, reason2 = resolve_citation("r.pdf", blocks, "诊断意见")
    assert reason2 == "ambiguous"
    assert cit2 is not None and set(cit2.candidate_pages) == {1, 2}


def test_page_map_candidate_pages() -> None:
    blocks, _ = separate_content_with_page_map(MULTI_PAGE)
    page_map = build_page_map(blocks)
    pages = candidate_pages_for_needle(page_map, "血常规未见异常")
    assert pages == [2]
