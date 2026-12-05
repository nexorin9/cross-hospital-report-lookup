"""字段级 CSV（任务 13）：只落白名单列，含出处四元组。"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List

from ..models import ReportDocument

CSV_COLUMNS = ("report_id", "name", "value", "unit", "ref_range", "file", "page", "block_id", "snippet", "status")


def write_csv(path: Path, documents: List[ReportDocument]) -> int:
    """写字段级 CSV，返回数据行数（不含表头）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for doc in documents:
            for field in doc.fields:
                row = field.as_row()
                writer.writerow({k: row.get(k, "") for k in CSV_COLUMNS})
                rows += 1
    return rows
