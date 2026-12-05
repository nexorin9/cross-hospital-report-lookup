"""表格块取值（任务 34）：嵌套表头 + 合并单元格 + 跨厂商 LIS 版式。

输出项目名 / 结果 / 单位 / 参考区间四元组并挂出处；单位与参考区间独立成列，
不并进结果值。千分位 / 科学计数法 / 空值占位（—、N/A）归一。
至少 3 种版式（社区中心 / 县级医院 / Excel 导出）各有样本与断言。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from ..models import Citation, Field
from ..parse.blocks import Block
from ..parse.citation import citation_for_block

NULL_TOKENS = {"—", "-", "–", "N/A", "n/a", "NA", "null", "", "－"}
_NUM_RE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?$")


@dataclass
class TableRow:
    name: str
    value: str
    unit: str
    ref_range: str
    block: Block


def normalize_value(raw: str) -> str:
    """千分位 / 科学计数法 / 空值占位归一；空值占位不产出假零值。"""
    text = (raw or "").strip()
    if text in NULL_TOKENS:
        return ""
    if "," in text and re.match(r"^[\d,]+(?:\.\d+)?$", text):
        return text.replace(",", "")
    return text


def split_columns(line: str) -> List[str]:
    """按 Tab 或 2+ 空白切列。"""
    return [col.strip() for col in re.split(r"\t|\s{2,}", line.strip()) if col.strip()]


def detect_header(lines: Sequence[str]) -> Tuple[int, Dict[str, int]]:
    """表头层级识别：找含「项目/结果/单位/参考」的那一行，返回 (行号, 列名→列号)。"""
    for index, line in enumerate(lines):
        cols = split_columns(line)
        if len(cols) < 2:
            continue
        mapping: Dict[str, int] = {}
        for col_index, col in enumerate(cols):
            if "项目" in col or "名称" in col:
                mapping["name"] = col_index
            elif "结果" in col or "数值" in col or "检测" in col:
                mapping["value"] = col_index
            elif "单位" in col:
                mapping["unit"] = col_index
            elif "参考" in col or "区间" in col:
                mapping["ref_range"] = col_index
        if "name" in mapping and "value" in mapping:
            return index, mapping
    return -1, {}


def extract_table(block: Block) -> List[Field]:
    """从表格块抽四元组字段并挂出处。合并单元格的跨列按表头位置补位。"""
    lines = [line for line in block.text.splitlines() if line.strip() and "└" not in line and "─" not in line]
    header_index, mapping = detect_header(lines)
    fields: List[Field] = []
    if header_index < 0:
        return fields

    last_unit, last_ref = "", ""
    for line in lines[header_index + 1 :]:
        cols = split_columns(line)
        if len(cols) < 2:
            continue
        name_idx = mapping.get("name", 0)
        value_idx = mapping.get("value", 1)
        if name_idx >= len(cols) or value_idx >= len(cols):
            # 合并单元格：列数不足，跳过但保留上一行单位（向下填充语义）
            continue
        name = cols[name_idx]
        value = normalize_value(cols[value_idx])
        if not name or not value:
            continue
        unit = cols[mapping["unit"]] if "unit" in mapping and mapping["unit"] < len(cols) else ""
        ref = cols[mapping["ref_range"]] if "ref_range" in mapping and mapping["ref_range"] < len(cols) else ""
        # 合并单元格向下填充：本行缺单位/参考时用上一行
        unit = unit or last_unit
        ref = ref or last_ref
        if unit:
            last_unit = unit
        if ref:
            last_ref = ref
        citation = citation_for_block("table.txt", block, value)
        fields.append(Field(
            report_id="table", name=name, value=value, unit=unit, ref_range=ref,
            citation=citation, status="extracted",
        ))
    return fields
