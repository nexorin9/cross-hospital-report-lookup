"""三级容错 JSON 解析（任务 41）。

对照参考实现 `modalprocessors.py:640 _robust_json_parse` /
`:666 _extract_all_json_candidates` / `:750 _extract_fields_with_regex`：

1. strict  —— 直接 json.loads（可能去掉前后空白）；
2. candidates —— 提取全部 JSON 对象候选（含 ```json 围栏、前后散文），逐个解析取字段最多的；
3. regex —— 字段级正则兜底，从文本里抠出 name/value 对。

三级皆失败 → 返回 (None, "strict"/"candidates"/"regex" 都不成立 → "failed")，
上层映射 SCHEMA_INVALID，不出猜测值。采用的级别记入审计元数据 tolerant_level。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

# 字段级兜底正则：匹配 "name": "value" 或 name：value 两种形态
_FIELD_RE = re.compile(
    r"""["']?(?P<name>[\u4e00-\u9fffA-Za-z][\u4e00-\u9fff\w·（）()/]{0,20})["']?\s*[:：]\s*"""
    r"""["']?(?P<value>[^"'}\n,，]{1,120})["']?"""
)


@dataclass
class ParseResult:
    payload: Optional[Dict[str, Any]]
    level: str            # strict / candidates / regex / failed
    attempts: List[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.attempts is None:
            self.attempts = []


def _strip_fence(text: str) -> str:
    """去掉代码围栏（```json ... ```）。"""
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text.strip()


def _all_object_candidates(text: str) -> List[str]:
    """扫描文本里所有平衡的 {...} 片段（字符串内的花括号做基本转义处理）。"""
    candidates: List[str] = []
    start = -1
    depth = 0
    in_str = False
    escape = False
    for index, char in enumerate(text):
        if in_str:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_str = False
            continue
        if char == '"':
            in_str = True
        elif char == "{":
            if depth == 0:
                start = index
            depth += 1
        elif char == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0:
                    candidates.append(text[start : index + 1])
                    start = -1
    return candidates


def _field_count(payload: Any) -> int:
    if isinstance(payload, dict) and isinstance(payload.get("fields"), list):
        return len(payload["fields"])
    return 0


def parse_tolerant(raw: str) -> ParseResult:
    """三级容错解析，返回采用的级别与 payload。"""
    attempts: List[str] = []
    text = (raw or "").strip()

    # 级别 1：严格解析
    try:
        payload = json.loads(text)
        attempts.append("strict")
        if isinstance(payload, dict):
            return ParseResult(payload, "strict", attempts)
    except (ValueError, TypeError):
        attempts.append("strict")

    # 级别 2：候选提取
    fenced = _strip_fence(text)
    candidates = _all_object_candidates(fenced)
    best: Optional[Dict[str, Any]] = None
    best_count = -1
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(parsed, dict):
            count = _field_count(parsed)
            if count > best_count:
                best, best_count = parsed, count
    if best is not None:
        attempts.append("candidates")
        return ParseResult(best, "candidates", attempts)
    attempts.append("candidates")

    # 级别 3：字段级正则兜底
    fields: List[Dict[str, str]] = []
    for match in _FIELD_RE.finditer(fenced):
        name = match.group("name").strip()
        value = match.group("value").strip()
        if name in ("name", "value", "fields", "prompt_version", "unit", "page", "block_id", "snippet"):
            continue
        if value:
            fields.append({"name": name, "value": value})
    if fields:
        attempts.append("regex")
        return ParseResult({"fields": fields, "prompt_version": ""}, "regex", attempts)
    attempts.append("regex")

    return ParseResult(None, "failed", attempts)
