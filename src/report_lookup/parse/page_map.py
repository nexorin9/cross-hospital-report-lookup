"""页级出处链三段映射（任务 7）。

对照参考实现三段（只读参考 github_ref/rag-anything/raganything/utils.py）：

1. separate_content_with_page_map (:175) —— 内容分离，返回每块 (start,end,page_idx) 区间，
   page_idx 拿不到写 None；本产品已在 blocks.py 落地，本模块直接取用其区间。
2. build_sanitized_page_map (:244) —— 把区间重表达到"规范化文本"坐标，定位不到的块跳过而不猜。
   本产品的文本块本身是连续子串，拼回正文时区间不漂移；仍按文档序前进游标，
   重复文本（如每页页脚）映射到各自那一次出现，而非第一个。
3. annotate_chunks_with_page_idx (:437) —— 只有所有候选跨度落在同一组页才标注，
   候选页集合 size != 1 即不标注（"an ambiguous position never produces a guess"）。
   本模块把它下沉到字段级：pages_for(span) 返回该跨度覆盖的页码集合。

对外主要 API：
- build_page_map(blocks) -> PageMap
- PageMap.pages_for_needle(blocks, needle) -> List[int]  候选页码集合
- PageMap.is_unique(pages) -> bool
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .blocks import Block


@dataclass
class PageMap:
    """规范化文本 + 与之一一对应的 (start, end, page) 区间（page 为 int，None 已剔除）。"""

    text: str
    intervals: List[Tuple[int, int, int]] = field(default_factory=list)

    def pages_for_span(self, start: int, end: int) -> List[int]:
        """返回与 [start,end) 相交的所有块的页码（升序去重）。"""
        ends = [e for _, e, _ in self.intervals]
        pages: List[int] = []
        index = bisect.bisect_right(ends, start)
        while index < len(self.intervals) and self.intervals[index][0] < end:
            pages.append(self.intervals[index][2])
            index += 1
        return sorted(set(pages))

    @staticmethod
    def is_unique(pages: Sequence[int]) -> bool:
        """候选页集合 size == 1 才唯一。"""
        return len(set(pages)) == 1


def build_sanitized_page_map(
    blocks: Sequence[Block],
    intervals: Sequence[Tuple[int, int, Optional[int]]],
) -> PageMap:
    """把块按文档序拼回正文，重表达区间到正文坐标；定位不到的块跳过（不猜）。"""
    parts: List[str] = []
    mapped: List[Tuple[int, int, int]] = []
    cursor = 0
    for block, (start, end, page) in zip(blocks, intervals):
        core = block.text
        if not core.strip():
            continue
        # 在前文里按文档序找本块文本的这次出现（重复页脚各自映射）
        position = _find_from(core, parts, cursor) if parts else 0
        if position < 0:
            continue
        cursor = position + len(core)
        if page is not None:
            mapped.append((position, cursor, page))
        parts.append(core)
    text = "".join(parts)
    return PageMap(text=text, intervals=mapped)


def _find_from(core: str, parts: List[str], cursor: int) -> int:
    """在已拼文本里从 cursor 起找 core（简化：只在本块前缀后查找）。"""
    joined = "".join(parts)
    # core 通常是本块新增内容，从 cursor（上一块末尾）起找
    position = joined.find(core, max(0, cursor - min(len(core), 80)))
    if position < 0:
        return joined.find(core)
    return position


def build_page_map(blocks: Sequence[Block]) -> PageMap:
    """从 blocks 直接构建（blocks 自带 start/end/page）。"""
    intervals = [(b.start, b.end, b.page) for b in blocks]
    # blocks 的 start/end 已经是全文坐标，直接作为规范化坐标（本产品无 sanitize 位移）
    mapped = [(b.start, b.end, b.page) for b in blocks if b.page is not None and b.text.strip()]
    first_start = min((b.start for b in blocks), default=0)
    text = ""
    if blocks:
        # 重建一份连续正文供 span 查找使用
        text = _rebuild_text(blocks, first_start)
        mapped = _shift_intervals(blocks, first_start)
    return PageMap(text=text, intervals=mapped)


def _rebuild_text(blocks: Sequence[Block], origin: int) -> str:
    """按 start 顺序把块文本拼接为连续正文（块间用空行分隔）。"""
    ordered = sorted(blocks, key=lambda b: b.start)
    parts: List[str] = []
    for block in ordered:
        parts.append(block.text.rstrip("\n"))
    return "\n\n".join(parts)


def _shift_intervals(blocks: Sequence[Block], origin: int) -> List[Tuple[int, int, int]]:
    """把块区间映射到 _rebuild_text 的坐标（按文档序累加块长度 + 分隔符）。"""
    ordered = sorted(blocks, key=lambda b: b.start)
    intervals: List[Tuple[int, int, int]] = []
    pos = 0
    for block in ordered:
        core = block.text.rstrip("\n")
        end = pos + len(core)
        if block.page is not None and core.strip():
            intervals.append((pos, end, block.page))
        pos = end + 2  # "\n\n"
    return intervals


def candidate_pages_for_needle(page_map: PageMap, needle: str) -> List[int]:
    """在规范化文本里定位 needle 的所有出现，返回其覆盖页码集合。"""
    if not needle:
        return []
    text = page_map.text
    pages: List[int] = []
    start = 0
    while True:
        idx = text.find(needle, start)
        if idx < 0:
            break
        pages.extend(page_map.pages_for_span(idx, idx + len(needle)))
        start = idx + 1
    return sorted(set(pages))
