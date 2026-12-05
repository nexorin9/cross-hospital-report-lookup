"""任务 41：三级容错 JSON 解析。

三种可解析形态（strict / candidates / regex）+ 三级皆失败四类用例。
"""

from __future__ import annotations

import json

from report_lookup.model.json_tolerant import parse_tolerant


def test_strict_json() -> None:
    raw = json.dumps({"fields": [{"name": "血红蛋白", "value": "103"}]}, ensure_ascii=False)
    result = parse_tolerant(raw)
    assert result.level == "strict"
    assert result.payload is not None
    assert result.payload["fields"][0]["name"] == "血红蛋白"


def test_candidates_with_fence_and_prose() -> None:
    raw = "模型输出如下：\n```json\n{\"fields\": [{\"name\": \"空腹血糖\", \"value\": \"9.85\"}]}\n```\n以上。"
    result = parse_tolerant(raw)
    assert result.level == "candidates"
    assert result.payload["fields"][0]["name"] == "空腹血糖"


def test_regex_fallback() -> None:
    raw = "血红蛋白: 103 g/L, 空腹血糖: 9.85 mmol/L"
    result = parse_tolerant(raw)
    assert result.level == "regex"
    names = {f["name"] for f in result.payload["fields"]}
    assert "血红蛋白" in names
    assert "空腹血糖" in names


def test_all_three_fail() -> None:
    raw = "完全没有任何结构化字段的一段散文文字。"
    result = parse_tolerant(raw)
    assert result.payload is None
    assert result.level == "failed"
    assert len(result.attempts) == 3


def test_candidates_picks_most_fields() -> None:
    raw = '前言 {"fields": [{"name":"A","value":"1"}]} 中间 {"fields": [{"name":"B","value":"2"},{"name":"C","value":"3"}]}'
    result = parse_tolerant(raw)
    assert result.level == "candidates"
    assert len(result.payload["fields"]) == 2
