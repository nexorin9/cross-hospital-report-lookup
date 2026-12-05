"""版式伪影剔除（任务 28）。

对照参考实现 `raganything/mineru_content.py` 的页眉页脚页码过滤与中文断句：
- 同一文本在 >= 30% 的页块中重复出现 → 判为页眉 / 页脚伪影；
- 页码行（"第 3 页 共 5 页" / "- 3 -" / "Page 3/5"）单独识别为伪影；
- 伪影块不进入字段抽取候选，且不参与页码统计；
- 中文断句：句末标点缺失时按标点 + 长度兜底切句，结果稳定可复现。
"""

from __future__ import annotations

import re
from typing import List, Sequence, Tuple

from .blocks import Block

REPEAT_RATIO = 0.30
MAX_LINE = 60

# 页码 / 页眉页脚形态
_PAGE_NUMBER_PATTERNS = (
    re.compile(r"^\s*第\s*\d+\s*页\s*(?:共\s*\d+\s*页)?\s*$"),
    re.compile(r"^\s*-\s*\d+\s*-\s*$"),
    re.compile(r"^\s*Page\s+\d+\s*(?:/\s*\d+)?\s*$", re.IGNORECASE),
    re.compile(r"^\s*\d+\s*/\s*\d+\s*$"),
)

_SENT_END = re.compile(r"[。！？；!?;]")


def is_page_number(line: str) -> bool:
    """是否页码行。"""
    stripped = line.strip()
    return any(p.match(stripped) for p in _PAGE_NUMBER_PATTERNS)


def _norm(line: str) -> str:
    return re.sub(r"\s+", "", line.strip())


def repeated_lines(blocks: Sequence[Block], ratio: float = REPEAT_RATIO) -> List[str]:
    """找出在 >= ratio 比例块中重复出现的短行（页眉 / 页脚）。

    只看每块首行与末行（页眉页脚通常出现在块边界），且行长度 <= MAX_LINE，
    避免把正文里反复出现的检验项目名误判为伪影。
    """
    total = len(blocks)
    if total == 0:
        return []
    counts: dict = {}
    for block in blocks:
        lines = [line for line in block.text.splitlines() if line.strip()]
        candidates = set()
        if lines:
            candidates.add(_norm(lines[0]))
            candidates.add(_norm(lines[-1]))
        for candidate in candidates:
            if candidate and len(candidate) <= MAX_LINE:
                counts[candidate] = counts.get(candidate, 0) + 1
    threshold = max(2, total * ratio)
    return [text for text, count in counts.items() if count >= threshold]


def filter_artifacts(blocks: Sequence[Block]) -> Tuple[List[Block], List[Block]]:
    """返回 (kept, artifacts)。page_number 行与重复页眉页脚行从块文本中剔除。"""
    repeated = set(repeated_lines(blocks))
    kept: List[Block] = []
    artifacts: List[Block] = []
    for block in blocks:
        if is_page_number(block.text.strip()):
            artifacts.append(block)
            continue
        clean_lines: List[str] = []
        dropped: List[str] = []
        for line in block.text.splitlines():
            normalized = _norm(line)
            if normalized in repeated or is_page_number(line):
                dropped.append(line)
            else:
                clean_lines.append(line)
        if dropped and not clean_lines:
            artifacts.append(block)
            continue
        if dropped:
            # 把剔除的伪影行登记为独立 artifact 块（不含正文、供审计计数）
            artifacts.append(
                Block(block_id=block.block_id + "-art", page=block.page,
                      block_type="artifact", text="\n".join(dropped),
                      start=block.start, end=block.end)
            )
            # 复制一份块，文本去掉伪影行（block id / 页码保留）
            clean = Block(
                block_id=block.block_id,
                page=block.page,
                block_type=block.block_type,
                text="\n".join(clean_lines),
                start=block.start,
                end=block.end,
            )
            kept.append(clean)
        else:
            kept.append(block)
    return kept, artifacts


def split_chinese_sentences(text: str, max_len: int = 80) -> List[str]:
    """中文断句：用句末标点切分；过长无标点段按 max_len 兜底切，结果稳定。"""
    text = (text or "").strip()
    if not text:
        return []
    segments: List[str] = []
    buf: List[str] = []
    for char in text:
        buf.append(char)
        if _SENT_END.match(char):
            segments.append("".join(buf).strip())
            buf = []
    if buf:
        tail = "".join(buf).strip()
        if len(tail) <= max_len:
            segments.append(tail)
        else:
            # 无标点长段按长度兜底切
            for index in range(0, len(tail), max_len):
                segments.append(tail[index : index + max_len])
    return [segment for segment in segments if segment]
