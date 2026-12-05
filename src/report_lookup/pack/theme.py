"""导出包主题层：令牌 + 组件样式 + 内联 SVG 图标。

样式只有两个来源，都随包分发：

- `assets/tokens.css` —— **唯一令牌真源**（色板 / 字号阶梯 / 间距 / 动效时长）；
- `assets/pack.css` —— 组件层，只允许 `var(--token)` 引用，不写裸色值。

本模块不引任何前端框架、不外链 CDN：导出包要能拷成**单文件**发给医生，
对方双击就能打开，院内网出不去也不影响。

图标一律内联 SVG（Lucide 风格路径，24×24 网格），**不用 emoji 当图标** ——
emoji 在打印稿与部分院内终端上会掉字，且不可控。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

# 组件层与令牌层的文件名（按顺序内联）
STYLE_FILES = ("tokens.css", "pack.css")

# 环境变量：允许部署时把 assets 目录挪到别处（院内主机常把静态资源放共享盘）
ASSETS_DIR_ENV = "REPORT_LOOKUP_ASSETS_DIR"

# 内联 SVG 图标库（Lucide 风格：24×24 网格、stroke=currentColor、无填充）
ICON_PATHS: Dict[str, str] = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "circle-check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "circle-x": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "circle-help": (
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
        '<path d="M12 17h.01"/>'
    ),
    "hourglass": (
        '<path d="M5 22h14"/><path d="M5 2h14"/>'
        '<path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.172V22"/>'
        '<path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>'
    ),
    "file-text": (
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/>'
        '<path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>'
    ),
    "layers": (
        '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/>'
        '<path d="m6.08 9.5-3.5 1.6a1 1 0 0 0 0 1.81l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9a1 1 0 0 0 0-1.83l-3.5-1.59"/>'
        '<path d="m6.08 14.5-3.5 1.6a1 1 0 0 0 0 1.81l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9a1 1 0 0 0 0-1.83l-3.5-1.59"/>'
    ),
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "download": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>'
    ),
    "printer": (
        '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>'
        '<path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/>'
        '<rect width="12" height="8" x="6" y="14" rx="1"/>'
    ),
    "copy": (
        '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/>'
        '<path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>'
    ),
    "external-link": (
        '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
    ),
    "refresh-cw": (
        '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/>'
        '<path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/>'
        '<path d="M8 16H3v5"/>'
    ),
    "triangle-alert": (
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>'
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
    ),
    "inbox": (
        '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/>'
        '<path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>'
    ),
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "loader": (
        '<path d="M12 2v4"/><path d="m16.2 7.8 2.9-2.9"/><path d="M18 12h4"/>'
        '<path d="m16.2 16.2 2.9 2.9"/><path d="M12 18v4"/><path d="m4.9 19.1 2.9-2.9"/>'
        '<path d="M2 12h4"/><path d="m4.9 4.9 2.9 2.9"/>'
    ),
    "square": '<rect width="18" height="18" x="3" y="3" rx="2"/>',
    "square-check": '<path d="m9 11 3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
}


def assets_dir() -> Path:
    """定位 assets 目录：先看环境变量，再从本文件向上找 tokens.css。"""
    override = os.environ.get(ASSETS_DIR_ENV)
    if override:
        candidate = Path(override).expanduser()
        if (candidate / "tokens.css").is_file():
            return candidate
        raise FileNotFoundError(
            "%s 指向的目录里没有 tokens.css：%s" % (ASSETS_DIR_ENV, candidate)
        )

    for parent in Path(__file__).resolve().parents:
        candidate = parent / "assets"
        if (candidate / "tokens.css").is_file():
            return candidate
    raise FileNotFoundError(
        "找不到 assets/tokens.css：请在项目目录内运行，或设置 %s" % ASSETS_DIR_ENV
    )


def load_asset(name: str) -> str:
    """读一个样式文件（令牌层或组件层）。"""
    path = assets_dir() / name
    if not path.is_file():
        raise FileNotFoundError("缺少导出包样式文件：%s" % path)
    return path.read_text(encoding="utf-8")


def load_styles() -> str:
    """令牌 + 组件层拼成导出包内联的 <style> 内容。"""
    return "\n\n".join(load_asset(name) for name in STYLE_FILES)


def icon(name: str, class_name: str = "icon") -> str:
    """返回内联 SVG 图标。图标一律走图标库，禁止 emoji 当图标。"""
    body = ICON_PATHS.get(name)
    if body is None:
        raise KeyError("未知图标：%s（可用：%s）" % (name, "、".join(sorted(ICON_PATHS))))
    return (
        '<svg class="%s" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true" focusable="false">%s</svg>' % (class_name, body)
    )
