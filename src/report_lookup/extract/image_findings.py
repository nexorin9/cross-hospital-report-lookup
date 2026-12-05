"""图像块所见描述（任务 35）：模型驱动，只描述所见，不给诊断建议。

无图像块样本上不得产出字段（防幻觉）；输出字段只含所见描述，
不含诊断 / 分期 / 治疗建议语义（模块层断言）。
模型不可达 → 返回稳定错误码 unavailable，不出字段。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from ..models import Field, ModelCall
from ..parse.blocks import Block
from ..parse.citation import citation_for_block
from .prompts import PROMPT_VERSION, render

FORBIDDEN = ("诊断", "分期", "治疗", "建议", "可免做")


@dataclass
class ImageExtractResult:
    fields: List[Field]
    error_code: str
    calls: List[ModelCall]


def _assert_no_advice(value: str) -> bool:
    return not any(word in value for word in FORBIDDEN)


def extract_image_findings(
    blocks: Sequence[Block],
    call_model: Optional[Callable[[str, str], Tuple[dict, ModelCall]]] = None,
) -> ImageExtractResult:
    """对图像块调模型抽所见；无图像块返回空字段（防幻觉）。

    call_model(prompt, prompt_version) -> (payload, call_meta)；测试注入假模型。
    """
    image_blocks = [b for b in blocks if b.block_type == "image"]
    if not image_blocks:
        return ImageExtractResult([], "", [])

    if call_model is None:
        return ImageExtractResult([], "unavailable", [])

    fields: List[Field] = []
    calls: List[ModelCall] = []
    for block in image_blocks:
        prompt = render("image", block.text)
        try:
            payload, meta = call_model(prompt, PROMPT_VERSION)
        except Exception:
            return ImageExtractResult([], "unavailable", calls)
        calls.append(meta)
        for item in payload.get("fields", []):
            value = item.get("value", "")
            if not value or not _assert_no_advice(value):
                continue
            fields.append(Field(
                report_id="image",
                name=item.get("name", "图像所见"),
                value=value,
                citation=citation_for_block("image.txt", block, value[:12]),
                status="extracted",
            ))
    return ImageExtractResult(fields, "", calls)
