"""内容分离 → 块区间 → 页码索引。

对照参考实现 `raganything/utils.py:175 separate_content_with_page_map`：
源实现把解析结果拆成「文本内容 + 多模态条目 + (start, end, page_idx) 字符区间」，
页码拿不到时写 None —— 注释写得很直白：让后面的阶段「跳过而不是猜」。

本模块沿用同一语义，但把区间下沉到「块」一级，并额外给出块类型
（text / table / image），供字段级出处链使用：每个字段最终要能指回
「第几页 · 第几块 · 原文片段」。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

# 文本层里的页标记（PDF 抽取文本层的常见形态之一）
PAGE_MARKER_RE = re.compile(r"^\s*<<\s*PAGE\s+(\d+)\s*>>\s*$", re.IGNORECASE)
# 文本层里的图像占位标记
IMAGE_MARKER_RE = re.compile(r"^\s*<<\s*IMAGE\s+([^>]*)\s*>>\s*$", re.IGNORECASE)
# 列分隔：制表符，或两格以上空白后接非空白
COLUMN_GAP_RE = re.compile(r"\t|\s{2,}\S")


@dataclass
class Block:
    """文档中的一个块：连续的非空行，带页码与类型。"""

    block_id: str
    page: Optional[int]
    block_type: str
    text: str
    start: int
    end: int


def classify(text: str) -> str:
    """按行形态判断块类型：图像 / 表格 / 文本。"""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return "text"
    if all(IMAGE_MARKER_RE.match(line.strip()) for line in lines):
        return "image"
    tableish = sum(1 for line in lines if len(COLUMN_GAP_RE.findall(line)) >= 2)
    if len(lines) >= 2 and tableish >= max(2, math.ceil(len(lines) * 0.6)):
        return "table"
    return "text"


def separate_content_with_page_map(content: str) -> Tuple[List[Block], List[Tuple[int, int, Optional[int]]]]:
    """把文档正文切成块，并给出每块的 (start, end, page_idx) 区间。

    返回 (blocks, page_intervals)：page_idx 为 None 表示该块所在页拿不到，
    下游按「跳过而不是猜」处理。
    """
    blocks: List[Block] = []
    intervals: List[Tuple[int, int, Optional[int]]] = []

    page: Optional[int] = None
    buf: List[str] = []
    buf_start = 0
    pos = 0
    counter = 0

    def flush() -> None:
        nonlocal buf, buf_start, counter
        if not buf:
            return
        text = "".join(buf)
        end = buf_start + len(text)
        if text.strip():
            block = Block(
                block_id="b%04d" % counter,
                page=page,
                block_type=classify(text),
                text=text,
                start=buf_start,
                end=end,
            )
            counter += 1
            blocks.append(block)
            intervals.append((block.start, block.end, block.page))
        buf = []

    for line in content.splitlines(keepends=True):
        stripped = line.strip()

        marker = PAGE_MARKER_RE.match(stripped)
        if marker:
            # 页标记行本身不入正文；先结算上一块，再翻页
            flush()
            page = int(marker.group(1))
            pos += len(line)
            buf_start = pos
            continue

        if IMAGE_MARKER_RE.match(stripped):
            # 图像块单独成块：后续字段要能指回「图在哪一页」
            flush()
            end = pos + len(line)
            block = Block(
                block_id="b%04d" % counter,
                page=page,
                block_type="image",
                text=stripped,
                start=pos,
                end=end,
            )
            counter += 1
            blocks.append(block)
            intervals.append((block.start, block.end, block.page))
            pos = end
            buf_start = pos
            continue

        if not stripped:
            flush()
            pos += len(line)
            buf_start = pos
            continue

        if not buf:
            buf_start = pos
        buf.append(line)
        pos += len(line)

    flush()
    return blocks, intervals
