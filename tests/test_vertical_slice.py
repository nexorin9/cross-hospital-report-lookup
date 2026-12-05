"""竖切验收：真实形态输入 → 带出处的字段 → 落盘产物。

覆盖三件事：
1. 文本层外院报告能抽出字段，且每条字段都带 file / page / block_id / snippet；
2. 无文本层扫描件被显式拒判（不是空字段假装成功）；
3. 四态汇总与实际产出逐项一致。
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from report_lookup.cli import main as cli_main
from report_lookup.ingest.dir_adapter import scan_directory

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_run_produces_fields_with_citation(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    assert cli_main(["run", "--input", str(FIXTURES), "--out", str(out_dir)]) == 0

    csv_path = out_dir / "fields.csv"
    assert csv_path.exists()
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert rows, "字段表不应为空"
    for row in rows:
        assert row["file"]
        assert row["block_id"]
        assert row["snippet"]
        assert row["page"], "字段必须带页码"

    names = {row["name"] for row in rows}
    assert "外院结论" in names
    assert any(row["page"] == "2" for row in rows), "跨页样本的结论应定位到第 2 页"


def test_summary_has_four_states(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    cli_main(["run", "--input", str(FIXTURES), "--out", str(out_dir)])

    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    for key in ("total", "successful", "failed", "skipped", "rejected"):
        assert key in summary, "汇总缺少 %s" % key

    assert summary["total"] == len(scan_directory(FIXTURES))
    assert summary["successful"] + summary["failed"] + summary["skipped"] + summary["rejected"] == summary["total"]


def test_scanned_pdf_is_rejected_not_emptied(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    cli_main(["run", "--input", str(FIXTURES), "--out", str(out_dir)])

    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    rejected = [doc for doc in summary["documents"] if doc["status"] == "rejected"]
    assert rejected, "无文本层扫描件应被判为拒判"
    codes = {doc["error_code"] for doc in rejected}
    assert "no_text_layer" in codes

    with (out_dir / "fields.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        assert row["value"], "拒判文档不得产出空值字段"
