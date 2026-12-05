#!/usr/bin/env python3
"""设计令牌守门脚本 —— 导出包样式的唯一纪律检查点。

用法：
    python3 scripts/check_tokens.py            # 检查项目内全部界面代码
    python3 scripts/check_tokens.py --quiet    # 只在失败时输出

检查项（对应 uis/UI_BASELINE.md 与 task.json 任务 2 的验收口径）：
    1. 令牌真源存在，且必备令牌组齐全（主色 / 语义四色 / 字号阶梯 / 间距栅格 /
       圆角 / 阴影 / 动效四档 / 中文字体栈 / tabular-nums）
    2. 令牌文件之外的界面代码没有裸色值（只允许 0 / 1px / 100% 这类非颜色裸值）
    3. 令牌文件里有 :focus-visible 焦点环规格，且没有 outline: none 了事
    4. 令牌文件里有 prefers-reduced-motion 降级块
    5. 界面代码里没有 emoji 当图标

退出码：0 = 全过；1 = 有失败项（逐条打印）。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_CSS = ROOT / "assets" / "tokens.css"
DESIGN_DOC = ROOT / "docs" / "DESIGN.md"

# 令牌文件自身不算「散写色值」；design-system/ 是生成器留档，不参与扫描。
TOKEN_FILES = {"tokens.css", "tokens.json", "theme.qss", "theme.py", "DESIGN.md", "MASTER.md"}
SCAN_EXTS = {".css", ".scss", ".less", ".html", ".htm", ".js", ".jsx", ".ts", ".tsx",
             ".vue", ".svelte", ".py", ".qss"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "out", "target",
             "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "design-system",
             "coverage", "site-packages"}

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002B00-\U00002BFF]"
)

# 必备令牌组：组名 → 该组必须出现的令牌前缀（至少命中一个即可）
REQUIRED_GROUPS: dict[str, tuple[str, ...]] = {
    "主色": ("--color-primary",),
    "语义四色-成功": ("--color-success",),
    "语义四色-警告": ("--color-warning",),
    "语义四色-危险": ("--color-danger",),
    "语义四色-信息": ("--color-info",),
    "焦点环": ("--color-ring",),
    "字号阶梯": ("--text-2xs", "--text-xs", "--text-sm", "--text-base", "--text-lg",
                 "--text-xl", "--text-2xl", "--text-3xl"),
    "间距栅格": ("--space-1", "--space-2", "--space-3", "--space-4", "--space-5",
                 "--space-6", "--space-8", "--space-10"),
    "圆角": ("--radius-sm", "--radius-md", "--radius-lg"),
    "阴影三级": ("--shadow-1", "--shadow-2", "--shadow-3"),
    "动效四档": ("--dur-1", "--dur-2", "--dur-3", "--dur-4"),
    "中文字体栈": ("--font-sans", "--font-mono"),
    "数字等宽": ("--font-weight-", "--table-row-height"),
}


def scan_code_files() -> list[Path]:
    hits: list[Path] = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in SCAN_EXTS:
            continue
        if p.name in TOKEN_FILES:
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        hits.append(p)
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description="设计令牌守门检查")
    ap.add_argument("--quiet", action="store_true", help="只在失败时输出")
    args = ap.parse_args()

    failures: list[str] = []
    notes: list[str] = []

    # 1) 令牌真源与必备组
    if not TOKEN_CSS.is_file():
        failures.append(f"令牌真源缺失：{TOKEN_CSS.relative_to(ROOT)}")
        tokens = ""
    else:
        tokens = TOKEN_CSS.read_text(encoding="utf-8")
        for group, prefixes in REQUIRED_GROUPS.items():
            if not any(name in tokens for name in prefixes):
                failures.append(f"令牌组缺失：{group}（期望 {' / '.join(prefixes)}）")
        if "tabular-nums" not in tokens:
            failures.append("令牌组缺失：数字等宽 tabular-nums 规定")

        # 3) 焦点环
        if ":focus-visible" not in tokens:
            failures.append("令牌文件缺 :focus-visible 焦点环规格")
        if re.search(r"outline\s*:\s*none", tokens) and ":focus-visible" not in tokens:
            failures.append("出现 outline: none 但没有替代焦点样式")

        # 4) 降级
        if "prefers-reduced-motion" not in tokens:
            failures.append("令牌文件缺 prefers-reduced-motion 降级块")

    # 2) 散写色值 + 5) emoji
    bare_total = 0
    emoji_total = 0
    for p in scan_code_files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        n = len(HEX_RE.findall(text))
        if n:
            bare_total += n
            failures.append(f"散写色值 {n} 处：{p.relative_to(ROOT).as_posix()}")
        m = len(EMOJI_RE.findall(text))
        if m:
            emoji_total += m
            failures.append(f"疑似 emoji 图标 {m} 处：{p.relative_to(ROOT).as_posix()}")

    if not DESIGN_DOC.is_file():
        failures.append(f"设计系统文档缺失：{DESIGN_DOC.relative_to(ROOT)}")

    notes.append(f"令牌真源：{TOKEN_CSS.relative_to(ROOT)}（{len(tokens.splitlines())} 行）")
    notes.append(f"界面代码散写色值 {bare_total} 处 / 疑似 emoji {emoji_total} 处")

    if failures:
        print("令牌守门检查：未通过")
        for f in failures:
            print(f"  - FAIL {f}")
        print(f"小计：{len(failures)} 项失败。基线见 uis/UI_BASELINE.md。")
        return 1

    if not args.quiet:
        print("令牌守门检查：全部通过")
        for n in notes:
            print(f"  - {n}")
        print("  - 必备令牌组齐全：主色 / 语义四色 / 焦点环 / 字号阶梯 / 间距栅格 / "
              "圆角 / 阴影三级 / 动效四档 / 中文字体栈 / tabular-nums")
        print("  - :focus-visible 焦点环规格与 prefers-reduced-motion 降级块均在位")
    return 0


if __name__ == "__main__":
    sys.exit(main())
