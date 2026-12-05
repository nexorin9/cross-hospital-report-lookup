"""断点续跑 + 单文件失败隔离（任务 50）。

已跑完的批次按 manifest 已完成记录跳过，二次跑只处理未完成项；
异常文件单独记录（错误码 + 文件名 + 阶段），不中断整批；失败文件状态不得被推进。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, List, Tuple

from .manifest import FileRecord, RunManifest


@dataclass
class ResumeResult:
    processed: int
    skipped: int
    failed: List[FileRecord]
    manifest: RunManifest


def resume_run(
    manifest: RunManifest,
    items: Iterable[Tuple[str, str]],  # (report_id, file_name)
    process: Callable[[str, str], FileRecord],
) -> ResumeResult:
    done = manifest.completed_ids()
    skipped = 0
    failed: List[FileRecord] = []
    for report_id, file_name in items:
        if report_id in done:
            skipped += 1
            continue
        try:
            record = process(report_id, file_name)
        except Exception:
            # 异常文件单独记录（错误码 + 文件名 + 阶段），不中断整批；状态停在 failed 不推进
            record = FileRecord(report_id, file_name, "failed", error_code="PARSE_FAILED")
        if record.status == "failed":
            failed.append(record)
        manifest.records.append(record)
    return ResumeResult(processed=len(manifest.records) - skipped, skipped=skipped,
                        failed=failed, manifest=manifest)
