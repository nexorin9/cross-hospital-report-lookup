"""可插拔解析后端注册表 + 默认文本层后端（任务 32）。

源 CLI 注释明确「standalone CLI 本身不做插件发现」，故这里自建注册路径：
注册表 名称 → (解析函数, 能力声明集合：text_layer / table / image)。
默认后端为院内可自托管、许可干净的文本层后端（读带页标记的文本层 / 文本 / Excel 导出），
产出页 + 块结构。对外只写「可插拔文档解析后端」，不绑定任一商用解析器。

后端缺失或能力不匹配 → 明确错误码（BACKEND_NOT_FOUND / CAPABILITY_MISMATCH），不静默返回空。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Set, Tuple

from ..models import ReportDocument
from .blocks import Block, separate_content_with_page_map
from .pdf_probe import has_text_layer

TEXT_LAYER = "text_layer"
TABLE = "table"
IMAGE = "image"


@dataclass
class BackendSpec:
    name: str
    parse: Callable[[Path], Tuple[List[Block], bool, str]]  # -> (blocks, has_text, note)
    capabilities: Set[str] = field(default_factory=set)


_REGISTRY: Dict[str, BackendSpec] = {}


def register(spec: BackendSpec) -> None:
    """注册一个解析后端。"""
    _REGISTRY[spec.name] = spec


def get(name: str) -> BackendSpec:
    """查后端；缺失抛 KeyError（调用方映射 BACKEND_NOT_FOUND）。"""
    if name not in _REGISTRY:
        raise KeyError("BACKEND_NOT_FOUND: %s" % name)
    return _REGISTRY[name]


def supports(name: str, capability: str) -> bool:
    try:
        return capability in get(name).capabilities
    except KeyError:
        return False


def list_backends() -> List[str]:
    return sorted(_REGISTRY)


def _default_text_layer_parse(path: Path) -> Tuple[List[Block], bool, str]:
    """默认后端：带页标记文本层 / 纯文本 / Excel 导出（CSV）→ 页 + 块。"""
    if path.suffix.lower() == ".pdf":
        has_text, note = has_text_layer(path)
        if not has_text:
            return [], False, note
        # 有文本层但默认后端不解析 PDF 内容（需专用后端），明确告知
        return [], True, "PDF 文本层需专用后端，请注册具备 text_layer 能力的 PDF 后端"
    raw = path.read_bytes()
    for encoding in ("utf-8", "gb18030"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="backslashreplace")
    blocks, _ = separate_content_with_page_map(text)
    return blocks, bool(text.strip()), "默认文本层后端"


def install_default() -> None:
    """安装默认文本层后端（模块导入时调用一次）。"""
    register(BackendSpec(
        name="default_text_layer",
        parse=_default_text_layer_parse,
        capabilities={TEXT_LAYER, TABLE, IMAGE},
    ))


install_default()


def parse_with(name: str, path: Path, required_capabilities=()) -> Tuple[List[Block], str]:
    """带能力检查的解析入口。返回 (blocks, note)；缺失 / 能力不匹配返回空 + 错误码。"""
    try:
        spec = get(name)
    except KeyError:
        return [], "BACKEND_NOT_FOUND"
    for capability in required_capabilities:
        if capability not in spec.capabilities:
            return [], "CAPABILITY_MISMATCH"
    blocks, _has_text, note = spec.parse(path)
    return blocks, note
