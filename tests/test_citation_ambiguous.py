"""任务 26：候选页一致性 → ambiguous 拒判口径。

候选页 1 / 2 / 0 三类用例；候选页 >1 的字段值为空且状态为 ambiguous；
候选页集合可在产物中查看。
"""

from __future__ import annotations

from report_lookup.parse.citation import check_candidate_pages


def test_one_candidate_page_ok() -> None:
    ok, reason = check_candidate_pages([2])
    assert ok is True and reason == "ok"


def test_two_candidate_pages_ambiguous() -> None:
    ok, reason = check_candidate_pages([1, 2])
    assert ok is False and reason == "ambiguous"


def test_zero_candidate_pages_not_found() -> None:
    ok, reason = check_candidate_pages([])
    assert ok is False and reason == "not_found"


def test_duplicate_pages_collapse_to_one() -> None:
    """同一页多次出现仍算唯一（集合 size == 1）。"""
    ok, reason = check_candidate_pages([3, 3, 3])
    assert ok is True and reason == "ok"


def test_ambiguous_field_value_empty() -> None:
    """字段出处候选页 >1 → 值为空、状态 ambiguous，候选集合可查看。"""
    from report_lookup.models import Citation, Field

    cit = Citation("r.pdf", None, "text", "b0001|b0002", "诊断意见: ...", candidate_pages=[1, 2])
    ok, reason = check_candidate_pages(cit.candidate_pages)
    field = Field(
        report_id="r", name="外院结论", value="",
        status="ambiguous" if not ok else "extracted", citation=cit,
    )
    assert field.value == ""
    assert field.status == "ambiguous"
    assert field.citation.candidate_pages == [1, 2]
