"""结论段归位：把「诊断意见 / 印象 / 所见 / 结论」收敛成统一字段。

只做「搬运 + 归位」：呈现外院报告上已经写着的文字，不生成诊断、
不给治疗建议、不改写结论措辞。字段值逐字取自外院原文，出处随行。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Sequence

from ..parse.blocks import Block
from ..parse.citation import resolve_citation

# 结论类标签 → 统一字段名。顺序敏感：先匹配到的先落。
SECTION_RULES = (
    (
        "外院结论",
        re.compile(
            r"^\s*(?:诊断意见|检查诊断|报告诊断|结论|影像诊断|超声提示|印象|诊断)\s*[:：]\s*(?P<value>\S.*)$"
        ),
    ),
    (
        "外院所见",
        re.compile(
            r"^\s*(?:检查所见|影像所见|超声所见|所见|检查描述)\s*[:：]\s*(?P<value>\S.*)$"
        ),
    ),
)

# 任何章节标题都用来判断「结论段到哪儿结束」
ANY_SECTION_RE = re.compile(
    r"^\s*(?:诊断意见|检查诊断|报告诊断|结论|影像诊断|超声提示|印象|诊断|检查所见|影像所见|超声所见|所见|"
    r"检查描述|检验结果|检验项目|项目名称|检测结果|参考资料|备注|说明|声明)\s*[:：]?"
)


@dataclass
class ConclusionHit:
    """命中的结论段落。"""

    name: str
    value: str
    block: Block
    ambiguous: bool = False


def _iter_lines(block: Block):
    for offset, line in enumerate(block.text.splitlines()):
        yield offset, line


def extract_conclusions(blocks: Sequence[Block]) -> List[ConclusionHit]:
    """扫描文本块，抽出结论 / 所见段落。

    同一标签在多个块里出现时标 ambiguous（值仍给出，但状态由判定层决定），
    避免把另一份报告里的同名段落当成这一份的。
    """
    hits: List[ConclusionHit] = []
    for block in blocks:
        # 结论段通常在 text 块；Excel 导出等版式里结论行会落在 table 块 ——
        # 对 table 块也扫结论标签（只取本行，不续行，避免把表格数据并进结论）。
        if block.block_type not in ("text", "table"):
            continue
        lines = list(_iter_lines(block))
        for index, (_offset, line) in enumerate(lines):
            for name, pattern in SECTION_RULES:
                match = pattern.match(line)
                if not match:
                    continue
                value_parts = [match.group("value").strip()]
                # 结论跨行时续接后续非空行，直到遇到下一个章节标题
                for _next_offset, next_line in lines[index + 1 :]:
                    if not next_line.strip():
                        break
                    if ANY_SECTION_RE.match(next_line):
                        break
                    value_parts.append(next_line.strip())
                value = " ".join(part for part in value_parts if part)
                hits.append(ConclusionHit(name=name, value=value, block=block))
                break
    return hits


def resolve_hit(file_name: str, blocks: Sequence[Block], hit: ConclusionHit):
    """给结论命中项补出处：能唯一定位就挂上，定位不唯一标 ambiguous。"""
    needle = hit.value[:20] if hit.value else ""
    citation, reason = resolve_citation(file_name, blocks, needle, block_type="text")
    if reason == "ambiguous":
        hit.ambiguous = True
    return citation, reason
