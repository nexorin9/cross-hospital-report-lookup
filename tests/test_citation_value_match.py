"""任务 27：值 ↔ 片段一致性校验。

一致 / 不一致 / 片段缺失三档用例；不一致字段不出值并带近似表述提示；
片段缺失不静默通过。
"""

from __future__ import annotations

from report_lookup.parse.citation import value_matches_snippet


def test_numeric_value_matches() -> None:
    ok, near = value_matches_snippet("12.40", "白细胞计数 12.40 ↑ 3.5-9.5")
    assert ok is True and near == ""


def test_numeric_value_mismatch_returns_near_text() -> None:
    ok, near = value_matches_snippet("99.9", "白细胞计数 12.40 ↑ 3.5-9.5")
    assert ok is False
    assert "12.40" in near, "近似表述应给片段里实际存在的数值"


def test_conclusion_phrase_matches() -> None:
    ok, _ = value_matches_snippet("血常规未见异常", "诊断意见: 血常规未见异常")
    assert ok is True


def test_conclusion_phrase_mismatch() -> None:
    ok, near = value_matches_snippet("肝功能异常", "诊断意见: 血常规未见异常")
    assert ok is False
    assert near


def test_missing_snippet_fails_loud() -> None:
    ok, _ = value_matches_snippet("12.40", "")
    assert ok is False, "片段缺失不得静默通过"


def test_thousands_separator_normalized() -> None:
    ok, _ = value_matches_snippet("1234.5", "计数 1,234.5 /uL")
    assert ok is True
