"""字段级出处下沉 + 候选一致性 + 值↔片段校验。

对照参考实现 `raganything/utils.py:437 annotate_chunks_with_page_idx`：
源实现只有在「所有候选跨度落在同一页」时才给块标注页码，否则直接 `continue`
—— 源注释写明 "an ambiguous position never produces a guess"。

本模块沿用同一口径并下沉到字段级：
- 任务 7 / 26：字段必须能唯一定位到一个块、且候选页集合 size == 1，否则 ambiguous 不出值；
- 任务 27：归一后的值必须能在所引片段里定位到对应表述，否则 ambiguous；
- 片段取「包含 needle 的那一行」，最长 MAX_SNIPPET，超出截断。
"""

from __future__ import annotations

import re
from typing import List, Optional, Sequence, Tuple

from ..models import Citation
from .blocks import Block

MAX_SNIPPET = 160


def candidate_blocks(blocks: Sequence[Block], needle: str, block_type: Optional[str] = None) -> List[Block]:
    """找出所有包含 needle 的候选块（可按块类型过滤）。"""
    hits: List[Block] = []
    for block in blocks:
        if block_type and block.block_type != block_type:
            continue
        if needle and needle in block.text:
            hits.append(block)
    return hits


def snippet_from(block: Block, needle: str = "") -> str:
    """取块内包含 needle 的那一行作为原文片段；取不到则给块首行。"""
    for line in block.text.splitlines():
        if needle and needle in line:
            snippet = line.strip()
            return snippet if len(snippet) <= MAX_SNIPPET else snippet[: MAX_SNIPPET - 1] + "…"
    snippet = " ".join(line.strip() for line in block.text.splitlines() if line.strip())
    return snippet if len(snippet) <= MAX_SNIPPET else snippet[: MAX_SNIPPET - 1] + "…"


def citation_for_block(file_name: str, block: Block, needle: str = "") -> Citation:
    """由已知块直接构造出处（抽取层已经知道值出自哪个块时走这条）。"""
    pages: List[int] = [block.page] if block.page is not None else []
    return Citation(
        file=file_name,
        page=block.page,
        block_type=block.block_type,
        block_id=block.block_id,
        snippet=snippet_from(block, needle),
        candidate_pages=pages,
    )


def resolve_citation(
    file_name: str,
    blocks: Sequence[Block],
    needle: str,
    block_type: Optional[str] = None,
) -> Tuple[Optional[Citation], str]:
    """按 needle 唯一定位出处。

    返回 (citation, reason)：reason ∈ {ok, not_found, ambiguous}。
    候选块多于一个即判 ambiguous —— 不给一个说不清出处的值。
    ambiguous 时仍返回一个带 candidate_pages 的 Citation（供人工核对），但值为空。
    """
    candidates = candidate_blocks(blocks, needle, block_type)
    if not candidates:
        return None, "not_found"
    if len(candidates) > 1:
        pages = sorted({c.page for c in candidates if c.page is not None})
        ambiguous_cit = Citation(
            file=file_name,
            page=None,
            block_type=candidates[0].block_type,
            block_id="|".join(c.block_id for c in candidates),
            snippet=snippet_from(candidates[0], needle),
            candidate_pages=pages,
        )
        return ambiguous_cit, "ambiguous"
    return citation_for_block(file_name, candidates[0], needle), "ok"


def check_candidate_pages(pages: Sequence[int]) -> Tuple[bool, str]:
    """任务 26：候选页集合 size != 1 → (False, 'ambiguous')。"""
    unique = set(pages)
    if len(unique) == 1:
        return True, "ok"
    if len(unique) == 0:
        return False, "not_found"
    return False, "ambiguous"


# ---- 任务 27：值 ↔ 片段一致性 ----

_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?")
_UNIT_WORDS = ("mg", "g", "ml", "mmol", "umol", "10^9", "10^12", "%", "mm", "cm", "kg", "u", "ng")


def _numbers(text: str) -> List[str]:
    # 千分位逗号（数字之间的逗号）先去掉，避免 1,234.5 被拆成两段
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text or "")
    return [m.group(0).replace(",", "") for m in _NUM_RE.finditer(cleaned)]


def value_matches_snippet(value: str, snippet: str) -> Tuple[bool, str]:
    """值必须能在片段中定位到对应表述，否则不一致。

    - 数值型：比较归一化后的关键数值是否出现在片段数字集合里；
    - 结论型：比较关键短语（去空白 / 去标点后）是否为片段子串。

    返回 (matched, near_text)：不一致时 near_text 给片段中实际存在的近似表述
    （供人工核对，不作为值）。
    """
    value = (value or "").strip()
    snippet = (snippet or "").strip()
    if not value or not snippet:
        return False, snippet[:MAX_SNIPPET]

    value_nums = _numbers(value)
    snippet_nums = _numbers(snippet)
    if value_nums:
        key = value_nums[0]
        if key in snippet_nums:
            return True, ""
        return False, _near_snippet(snippet)

    def norm(text: str) -> str:
        return re.sub(r"[\s，,。:：;；、]", "", text)

    if norm(value) in norm(snippet) or value in snippet:
        return True, ""
    return False, _near_snippet(snippet)


def _near_snippet(snippet: str) -> str:
    """给片段中的近似表述（截断），供人工核对。"""
    candidate = (snippet or "").strip()
    return candidate if len(candidate) <= MAX_SNIPPET else candidate[: MAX_SNIPPET - 1] + "…"
