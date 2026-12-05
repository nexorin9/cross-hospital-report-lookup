"""解析缓存键与命中（任务 49）。

缓存键 sha256(source_sha256|model|prompt_version)，命中即复用解析结果；
缓存目录 .state/cache/ 可安全清理（清理后重跑结果一致）。
运行清单 runs/<run_id>/manifest.json 逐文件字段：状态 / 耗时 / 模型调用数 / 依据条号 / 结果哈希。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, Optional

from .incremental import IncrementalKey


def cache_key(key: IncrementalKey) -> str:
    return hashlib.sha256(key.signature().encode("utf-8")).hexdigest()


class ResultCache:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, key: IncrementalKey) -> Optional[dict]:
        path = self.cache_dir / (cache_key(key) + ".json")
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return None

    def put(self, key: IncrementalKey, result: dict) -> None:
        path = self.cache_dir / (cache_key(key) + ".json")
        path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    def clear(self) -> int:
        count = 0
        for path in self.cache_dir.glob("*.json"):
            path.unlink()
            count += 1
        return count
