"""模态路由（任务 8）：文本块 / 表格块 / 图像块分流。

分流语义对照参考实现 `raganything/modalprocessors.py` 的图像 / 表格 / 文本分流，
改写为医院报告口径：每块按 block_type 分到对应处理器，只做抽取，
不产生诊断或治疗建议（模块层断言）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Sequence, Tuple

from ..parse.blocks import Block

FORBIDDEN_ADVICE_WORDS = ("建议", "可免做", "免做", "治疗", "诊断意见:建议")


@dataclass
class RoutedBlock:
    block: Block
    handler: str


def route(blocks: Sequence[Block]) -> Dict[str, List[Block]]:
    """按 block_type 分成 text / table / image 三路。"""
    result: Dict[str, List[Block]] = {"text": [], "table": [], "image": []}
    for block in blocks:
        bucket = block.block_type if block.block_type in result else "text"
        result[bucket].append(block)
    return result


def forbid_advice(value: str) -> bool:
    """模块层断言：输出不含诊断或治疗建议语义。"""
    text = value or ""
    return not any(word in text for word in FORBIDDEN_ADVICE_WORDS)


def extract_from_block(
    block: Block,
    handlers: Dict[str, Callable[[Block], List[dict]]],
) -> Tuple[List[dict], str]:
    """按块类型选处理器抽字段，返回 (fields, handler)。缺处理器返回空 + 错误码。"""
    handler_name = block.block_type if block.block_type in handlers else "text"
    fn = handlers.get(handler_name)
    if fn is None:
        return [], "NO_HANDLER"
    return fn(block), handler_name
