"""增量跳过（任务 48）：内容指纹 sha256 + model + prompt_version。

对照源 `batch_parser.py:318 _filter_incremental_files`（size + mtime_ns + md5 + parse_config），
本产品改为内容指纹 sha256 + model + prompt_version：三者都相同才跳过，版本变了必须重解析。
文件改名但内容相同 → 仍跳过（内容指纹语义）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional


@dataclass
class IncrementalKey:
    source_sha256: str
    model: str
    prompt_version: str

    def signature(self) -> str:
        return "%s|%s|%s" % (self.source_sha256, self.model, self.prompt_version)


def should_skip(key: IncrementalKey, state: Dict[str, str]) -> bool:
    """state 里记录上次成功签名 → 本次签名相同即跳过。"""
    return state.get(key.source_sha256) == key.signature()


def mark_done(key: IncrementalKey, state: Dict[str, str]) -> None:
    state[key.source_sha256] = key.signature()


def filter_new(items: Iterable[IncrementalKey], state: Dict[str, str]) -> tuple:
    """返回 (待处理, 跳过数)。"""
    todo, skipped = [], 0
    for key in items:
        if should_skip(key, state):
            skipped += 1
        else:
            todo.append(key)
    return todo, skipped
