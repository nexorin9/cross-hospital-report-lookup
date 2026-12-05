"""无文本层探测（任务 33）：扫描件 / 空白页 / 正常文本层三档。

页面无可提取字符层或字符层为扫描噪声 → no_text_layer；
探测结果进产物状态与拒判清单，字段为空；单文件失败不影响整批（编排层保证）。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Tuple

from .pdf_probe import has_text_layer

# 扫描噪声：PDF 里偶发的乱码字符层（非报告正文）
_NOISE_RE = re.compile(r"^[\s\W\d]{0,40}$")


def probe(path: Path) -> Tuple[bool, str]:
    """返回 (有可用文本层, 原因码)。原因码 ∈ {ok, no_text_layer, blank_page}。"""
    if path.suffix.lower() == ".pdf":
        has_text, note = has_text_layer(path)
        if not has_text:
            return False, "no_text_layer"
        return True, "ok"
    raw = path.read_bytes()
    for encoding in ("utf-8", "gb18030"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        return False, "no_text_layer"
    if not text.strip():
        return False, "blank_page"
    # 字符层全是噪声（无可识别中文/字母词）
    meaningful = [line for line in text.splitlines() if re.search(r"[\u4e00-\u9fffA-Za-z]{2,}", line)]
    if not meaningful:
        return False, "no_text_layer"
    return True, "ok"
