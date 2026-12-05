"""运行清单 runs/<run_id>/manifest.json（任务 49 / 50 / 56）。

逐文件字段：状态 / 耗时 / 错误码 / 模型调用数 / 依据条号 / 结果哈希 / 重试次数。
断点续跑按 manifest 已完成记录跳过（任务 50）。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class FileRecord:
    report_id: str
    file_name: str
    status: str
    elapsed_ms: int = 0
    error_code: str = ""
    model_calls: int = 0
    basis: List[str] = field(default_factory=list)
    result_hash: str = ""
    retries: int = 0

    def as_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class RunManifest:
    run_id: str
    records: List[FileRecord] = field(default_factory=list)

    def path(self, runs_dir: Path) -> Path:
        return Path(runs_dir) / self.run_id / "manifest.json"

    def save(self, runs_dir: Path) -> Path:
        path = self.path(runs_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"run_id": self.run_id, "records": [r.as_dict() for r in self.records]}
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, runs_dir: Path, run_id: str) -> "RunManifest":
        path = Path(runs_dir) / run_id / "manifest.json"
        if not path.exists():
            return cls(run_id)
        payload = json.loads(path.read_text(encoding="utf-8"))
        return cls(run_id, [FileRecord(**r) for r in payload["records"]])

    def completed_ids(self) -> set:
        return {r.report_id for r in self.records if r.status in ("success", "skipped", "rejected")}
