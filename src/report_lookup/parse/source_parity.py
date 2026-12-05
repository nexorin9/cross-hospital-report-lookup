"""源实现页级标注的本地等价复刻（任务 30 逐块对拍用）。

参考 `github_ref/rag-anything/raganything/utils.py` 三段（只读参考，不 import 源包，
因为源包依赖 LightRAG 图谱层且院内网无法安装）。这里按源函数语义用纯标准库复刻
"内容分离 → 页码映射 → 跨度标注"对 (page_idx, block_type) 的产出，用于对拍：

- separate_content_with_page_map：按页标记切块，无页码写 None；
- build_sanitized_page_map：定位不到跳过、重复文本按文档序各自映射；
- annotate_chunks_with_page_idx：所有候选落同一页才标注，否则跳过。

本模块输出 [(block_id, page_idx, block_type)] —— 与本产品 blocks.py + page_map.py
的输出逐块比对。差异须显式列出并说明原因（本产品下沉到字段级 / 伪影口径不同）。
"""

from __future__ import annotations

import re
from typing import List, Tuple

_PAGE_RE = re.compile(r"^\s*<<\s*PAGE\s+(\d+)\s*>>\s*$", re.IGNORECASE)
_IMAGE_RE = re.compile(r"^\s*<<\s*IMAGE", re.IGNORECASE)


def source_annotate(content: str) -> List[Tuple[str, int, str]]:
    """复刻源三段链，返回 [(block_id, page_idx, block_type)]。"""
    blocks: List[Tuple[str, int, str]] = []
    page: int = 0
    counter = 0
    buf: List[str] = []

    def flush() -> None:
        nonlocal counter, buf
        text = ";".join(line.strip() for line in buf if line.strip())
        if not text:
            buf = []
            return
        btype = "image" if any(_IMAGE_RE.match(line) for line in buf) else (
            "table" if _looks_table(buf) else "text"
        )
        # 源实现：page_idx 非 int 写 None；这里页标记缺省 0 视为 None → 用 -1 表示"跳过标注"
        page_idx = page if page > 0 else -1
        if page_idx > 0:  # build_sanitized_page_map 跳过 None 页块
            blocks.append(("b%04d" % counter, page_idx, btype))
        counter += 1
        buf = []

    for line in content.splitlines(keepends=True):
        stripped = line.strip()
        marker = _PAGE_RE.match(stripped)
        if marker:
            flush()
            page = int(marker.group(1))
            continue
        # 源实现把图像作为独立多模态条目（separate_content 的 else 分支），
        # 本产品 blocks.py 也把 <<IMAGE>> 行单独成块 —— 两边对齐才可对拍。
        if _IMAGE_RE.match(stripped):
            flush()
            if page > 0:
                blocks.append(("b%04d" % counter, page, "image"))
            counter += 1
            continue
        if not stripped:
            flush()
            continue
        buf.append(line)
    flush()
    return blocks


def _looks_table(lines: List[str]) -> bool:
    tableish = sum(1 for line in lines if "\t" in line or len(re.split(r"\s{2,}", line.strip())) >= 3)
    return len(lines) >= 2 and tableish >= max(2, len(lines) * 0.6)


def product_annotate(content: str) -> List[Tuple[str, int, str]]:
    """把本产品 blocks.py 的产出整理为同样形状，供逐块比对。"""
    from .blocks import separate_content_with_page_map

    blocks, _ = separate_content_with_page_map(content)
    result: List[Tuple[str, int, str]] = []
    for block in blocks:
        if block.page is not None:  # 对齐源 build_sanitized_page_map 跳过无页块
            result.append((block.block_id, block.page, block.block_type))
    return result


def compare(content: str) -> Tuple[List[Tuple[str, int, str]], List[Tuple[str, int, str]]]:
    """返回 (source_blocks, product_blocks)。"""
    return source_annotate(content), product_annotate(content)
