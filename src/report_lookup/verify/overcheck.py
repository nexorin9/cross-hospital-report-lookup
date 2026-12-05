"""过度检查对照（任务 21）：项目名归一 + 集合求交 + 依据条号输出。

依据：`domain/rules/医保违规负面清单.md` §1 第38条第2项 +
`domain/corpus/regulation/regulation_735_...html` 第十五条（国务院令第735号）。

只输出「外院已做同项」的事实与依据条号，不给免做建议 —— 能不能免做由医生判。
模块层断言：输出字段集合不含「建议 / 可免做 / 诊断」等语义。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Set, Tuple

BASIS = "国务院令第735号 第三十八条（二）/ 第十五条（医保违规负面清单.md §1）"

# 同义词 / 修饰词归一（保守：只归一公认同义，避免把不同部位误并为同项）
_SYNONYMS: Dict[str, str] = {
    "血常规(五分类)": "血常规", "血常规检查": "血常规",
    "空腹血糖测定": "空腹血糖", "葡萄糖测定": "空腹血糖",
    "胸部CT平扫": "胸部CT", "胸部计算机断层扫描": "胸部CT",
    "肝功生化": "肝功能", "肝功能生化": "肝功能",
}

# 否定语义：不同部位 / 不同检查不命中
_NEGATION_HINTS = ("不同部位", "对侧", "左侧与右侧", "非同项")

_FORBIDDEN_WORDS = ("建议", "可免做", "免做", "诊断意见", "治疗")


def normalize_name(name: str) -> str:
    """去修饰词 / 同义词 / 中英文标点差异 → 标准项目名。"""
    text = (name or "").strip()
    text = text.replace("（", "(").replace("）", ")").replace("，", ",")
    if text in _SYNONYMS:
        return _SYNONYMS[text]
    return text


@dataclass
class OvercheckHit:
    external_name: str
    normalized_name: str
    report_id: str
    citation: object
    basis: str = BASIS

    def as_dict(self) -> Dict[str, object]:
        return {
            "external_name": self.external_name, "normalized_name": self.normalized_name,
            "report_id": self.report_id,
            "citation": self.citation.as_dict() if hasattr(self.citation, "as_dict") else self.citation,
            "basis": self.basis,
        }


def check_overcheck(
    external_items: Iterable[Tuple[str, str, object]],
    local_items: Iterable[str],
) -> Tuple[List[OvercheckHit], Set[str]]:
    """外院已做项目 ∩ 本院拟开项目。返回 (命中项, 未命中集合)。

    external_items: [(项目名, report_id, citation)]
    local_items: 本院拟开项目名列表
    """
    local_norm = {normalize_name(name) for name in local_items}
    hits: List[OvercheckHit] = []
    unmatched: Set[str] = set()
    for name, report_id, citation in external_items:
        normalized = normalize_name(name)
        if normalized in local_norm and not any(hint in name for hint in _NEGATION_HINTS):
            hits.append(OvercheckHit(name, normalized, report_id, citation))
        else:
            unmatched.add(normalized)
    return hits, unmatched


def assert_no_advice(hits: List[OvercheckHit]) -> bool:
    """模块层断言：输出不含建议类语义（只给事实与依据）。"""
    for hit in hits:
        blob = hit.external_name + hit.normalized_name + hit.basis
        for word in _FORBIDDEN_WORDS:
            if word in blob:
                return False
    return True
