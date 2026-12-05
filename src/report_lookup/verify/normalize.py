"""值域归一（任务 19）：单位 / 参考区间 / 日期归一 + 值与原文不符即拒判。

归一后的值若不能在所引片段中定位到对应表述，该字段拒判不取值（ambiguous）。
保留原文值与归一值两列，归一不改写原始片段。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from ..parse.citation import value_matches_snippet

# 单位别名 → 标准单位
_UNIT_ALIASES: Dict[str, str] = {
    "10^9/l": "10^9/L", "10E9/L": "10^9/L", "10*9/L": "10^9/L",
    "10^12/l": "10^12/L", "g/l": "g/L", "G/L": "g/L",
    "mmol/l": "mmol/L", "umol/l": "μmol/L", "μmol/l": "μmol/L",
    "mg/dl": "mg/dL", "mg/l": "mg/L", "ng/ml": "ng/mL",
}
_NUM_RE = re.compile(r"(-?\d+(?:[.,]\d+)?)")
_DATE_PATTERNS = (
    re.compile(r"(?P<y>\d{4})[-/.](?P<m>\d{1,2})[-/.](?P<d>\d{1,2})"),
    re.compile(r"(?P<y>\d{4})(?P<m>\d{2})(?P<d>\d{2})"),
)


@dataclass
class NormalizedValue:
    raw: str
    value: str
    unit: str
    ref_low: str
    ref_high: str
    operator: str
    group: str
    date: str
    date_unparsed: bool
    basis: str = "值与原文一致性：源 utils.py:437 歧义不产猜测语义"


def normalize_number(raw: str) -> str:
    """去千分位、统一小数点；归一失败保留原文。"""
    text = (raw or "").strip().replace(",", "")
    match = _NUM_RE.search(text)
    return match.group(1) if match else text


def normalize_unit(unit: str) -> str:
    """单位别名归一到标准单位。"""
    text = (unit or "").strip()
    return _UNIT_ALIASES.get(text, _UNIT_ALIASES.get(text.lower(), text))


def split_reference(ref: str) -> Tuple[str, str, str]:
    """参考区间拆上下界 + 比较符。"""
    text = (ref or "").strip()
    if not text:
        return "", "", ""
    operator_match = re.match(r"^([<>≥≤]=?)", text)
    operator = operator_match.group(1) if operator_match else ""
    # 区间分隔（连字符/波浪/至）先归一化，避免把上界的负号误判
    body = re.sub(r"^[<>≥≤]=?", "", text)
    body = re.sub(r"\s*(?:-|~|～|至)\s*", " ", body)
    nums = re.findall(r"\d+(?:[.,]\d+)?", body)
    nums = [n.replace(",", "") for n in nums]
    if len(nums) >= 2:
        return nums[0], nums[1], operator
    return nums[0] if nums else "", "", operator


def normalize_date(text: str) -> Tuple[str, bool]:
    """日期多格式归一到 YYYY-MM-DD；解析失败保留原文并标 unparsed，不猜。"""
    text = (text or "").strip()
    for pattern in _DATE_PATTERNS:
        match = pattern.search(text)
        if match:
            y, m, d = match.group("y"), int(match.group("m")), int(match.group("d"))
            if 1 <= m <= 12 and 1 <= d <= 31:
                return "%s-%02d-%02d" % (y, m, d), False
    return text, True


def verify_value_in_snippet(value: str, snippet: str, raw: str = "") -> Tuple[bool, str]:
    """归一后的值必须能在所引片段中定位到对应表述，否则拒判。"""
    normalized = normalize_number(value or raw)
    return value_matches_snippet(normalized, snippet)
