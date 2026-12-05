"""解析前脱敏遮蔽层（任务 6）。

遮蔽在解析入口最先执行：命中姓名 / 住院号 / 门诊号 / 身份证 / 手机号 / 住址处
替换为占位符。产物与回写载荷只保留 report_id + 块 id + 页码 + 片段 + 结构化字段，
患者关联由平台按 report_id 反查，本产品不落患者可识别明细。

保留脱敏前后对照计数（遮蔽条数）进运行清单，供审计但不含原文。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

PLACEHOLDER = "<已脱敏>"

# 命中规则：标签后接具体值的形态（覆盖报告里常见的"姓名：张三"）
_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("姓名", re.compile(r"(?P<label>姓名\s*[:：]\s*)([\u4e00-\u9fff]{2,4})(?=[\s,，;；\n]|$)")),
    ("住院号", re.compile(r"(?P<label>(?:住院号|住院流水号)\s*[:：]\s*)([A-Z0-9]{6,20})")),
    ("门诊号", re.compile(r"(?P<label>(?:门诊号|就诊号)\s*[:：]\s*)([A-Z0-9]{6,20})")),
    ("身份证", re.compile(r"(?P<label>(?:身份证(?:号)?)\s*[:：]\s*)([0-9Xx]{15,18})")),
    ("手机号", re.compile(r"(?P<label>(?:手机|联系电话|电话)\s*[:：]\s*)(1[3-9]\d{9})")),
    ("住址", re.compile(r"(?P<label>(?:住址|地址|家庭住址)\s*[:：]\s*)([\u4e00-\u9fff0-9A-Za-z小区街道号楼室单元]{4,60})")),
]


@dataclass
class RedactResult:
    text: str
    counts: Dict[str, int]
    total: int


def mask_text(text: str) -> RedactResult:
    """遮蔽所有可识别明细，返回脱敏文本 + 分类计数（不含原文）。"""
    counts: Dict[str, int] = {}
    result = text or ""
    for kind, pattern in _PATTERNS:
        def repl(match: re.Match) -> str:
            counts[kind] = counts.get(kind, 0) + 1
            return match.group("label") + PLACEHOLDER
        result = pattern.sub(repl, result)
    return RedactResult(text=result, counts=counts, total=sum(counts.values()))


def looks_like_patient_detail(text: str) -> bool:
    """产物侧 grep 断言：文本里是否残留可识别明细（不含占位符）。"""
    for _kind, pattern in _PATTERNS:
        # 把"标签：值"里的值找出来，若不是占位符即疑似残留
        for match in pattern.finditer(text):
            value = match.group(2)
            if value and value != PLACEHOLDER[1:-1] and PLACEHOLDER not in value:
                # 排除报告里"姓名:<已脱敏>"这类已是占位的情况（正则不会命中中文2-4字的占位）
                return True
    # 裸身份证 / 手机号（无标签）
    if re.search(r"(?<!\d)[1-9]\d{16}[0-9Xx](?!\d)", text):
        return True
    if re.search(r"(?<!\d)1[3-9]\d{9}(?!\d)", text):
        return True
    return False


def redaction_manifest(counts: Dict[str, int]) -> Dict[str, object]:
    """运行清单里的脱敏条目：只有计数，不含原文。"""
    return {"redaction_counts": counts, "redaction_total": sum(counts.values())}
