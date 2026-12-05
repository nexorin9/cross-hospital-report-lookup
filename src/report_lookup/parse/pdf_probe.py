"""PDF 文本层探测（粗粒度）。

外院扫描件很常见：拿到手只有图像，没有可选中的字符层。这类文件必须
显式判「无文本层」并拒判，不能产出空字段假装成功，也不能让整批被拖住。

本模块只回答一个问题：这份 PDF 里有没有画过文字（BT…ET 段里出现 Tj/TJ）。
真正的 PDF 解析后端由后续任务以可插拔方式接入（parse/backend.py），
本模块的粗判用于「早拒判」，不替代后端。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Tuple

_TEXT_DRAW_RE = re.compile(rb"BT\b.*?(?:Tj|TJ)\b.*?ET", re.S)
PDF_MAGIC = b"%PDF"


def is_pdf(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(5) == PDF_MAGIC
    except OSError:
        return False


def has_text_layer(path: Path) -> Tuple[bool, str]:
    """返回 (是否有文本层, 说明)。"""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return False, "读取失败：%s" % exc
    if not data.startswith(PDF_MAGIC):
        return False, "不是 PDF 文件"
    if _TEXT_DRAW_RE.search(data):
        return True, "PDF 含文本层"
    return False, "PDF 无文本层（仅图像，需 OCR 或人工补录）"
