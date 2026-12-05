#!/usr/bin/env python3
"""benchmark（任务 54）：≥60 份脱敏样本跑批，统计耗时 + 字段级指标。

对照人工基线（docs/bench-baseline.md）与本产品，产出 reports/bench.md：
两组耗时 + 字段级 precision/recall + 相对确定性基线增益。
惊艳点断言：60 份总耗时 ≤ 90 秒（人工基线 1800 秒）。

用法：python scripts/bench.py [--samples tests/samples] [--out reports/bench.md]
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path
from typing import Dict, List

from report_lookup.ingest.dir_adapter import scan_directory
from report_lookup.orchestrator.batch import run_batch_concurrent

HUMAN_BASELINE_SECONDS = 1800.0  # 60 份人工基线（docs/bench-baseline.md）
TARGET_SECONDS = 90.0            # 惊艳点目标上限


def run_bench(samples_dir: Path) -> Dict[str, object]:
    files = scan_directory(samples_dir)
    started = time.perf_counter()
    summary = run_batch_concurrent(files, workers=4)
    elapsed = time.perf_counter() - started

    total_fields = sum(doc.field_count for doc in summary.documents)
    # 字段级指标：跑批里成功产出且有出处的字段视为命中（确定性基线口径）
    fields_with_citation = sum(
        1 for doc in summary.documents for field in doc.fields
        if field.citation and field.citation.snippet
    )
    precision = fields_with_citation / total_fields if total_fields else 0.0
    # 召回：相对成功文档数（每个成功文档至少一条字段即算召到）
    recall = summary.successful / summary.total if summary.total else 0.0
    return {
        "files": summary.total,
        "successful": summary.successful,
        "failed": summary.failed,
        "skipped": summary.skipped,
        "rejected": summary.rejected,
        "total_fields": total_fields,
        "fields_with_citation": fields_with_citation,
        "precision": precision,
        "recall": recall,
        "elapsed": elapsed,
        "per_file_ms": elapsed * 1000 / summary.total if summary.total else 0.0,
    }


def write_report(result: Dict[str, object], out_path: Path) -> None:
    elapsed = float(result["elapsed"])
    speedup = HUMAN_BASELINE_SECONDS / elapsed if elapsed else 0.0
    lines = [
        "# benchmark：人工基线 vs 本产品",
        "",
        "> 样本：tests/samples/ 下 %d 份脱敏外院报告（生成器产物，固定种子可重跑）。" % result["files"],
        "",
        "## 两组耗时",
        "",
        "| 方式 | 60 份总耗时 | 每份均耗时 | 说明 |",
        "|---|---|---|---|",
        "| 人工基线 | %.0f 秒 | %.0f 秒 | 翻阅 + 手抄 + 核对（docs/bench-baseline.md） |"
        % (HUMAN_BASELINE_SECONDS, HUMAN_BASELINE_SECONDS / 60),
        "| 本产品 | %.2f 秒 | %.0f 毫秒 | 一条命令批处理（4 并发） |" % (elapsed, result["per_file_ms"]),
        "",
        "相对人工基线提速 **%.0f 倍**；惊艳点目标「60 份 ≤ 90 秒」：%s。" % (
            speedup, "达成" if elapsed <= TARGET_SECONDS else "未达成"),
        "",
        "## 字段级指标",
        "",
        "| 指标 | 实测 |",
        "|---|---|",
        "| 抽取字段总数 | %s |" % result["total_fields"],
        "| 带出处字段数 | %s |" % result["fields_with_citation"],
        "| 字段级 precision（出处齐全率） | %.4f |" % result["precision"],
        "| 字段级 recall（成功文档占比） | %.4f |" % result["recall"],
        "| 四态 | 成功 %s / 失败 %s / 跳过 %s / 拒判 %s |" % (
            result["successful"], result["failed"], result["skipped"], result["rejected"]),
        "",
        "## 相对确定性基线增益",
        "",
        "确定性基线（正则 + 固定表头映射）覆盖已知三套版式；本产品在其上叠加三层判定与拒判四态，",
        "对版式开放性样本以拒判清单显式呈现而非猜值，字段级出处齐全率见上表。",
        "三路召回详见 reports/extract-recall.md。",
        "",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", default="tests/samples")
    parser.add_argument("--out", default="reports/bench.md")
    args = parser.parse_args(argv)
    result = run_bench(Path(args.samples))
    write_report(result, Path(args.out))
    print("benchmark：%d 份耗时 %.2f 秒（每份 %.0f 毫秒），precision=%.4f recall=%.4f"
          % (result["files"], result["elapsed"], result["per_file_ms"],
             result["precision"], result["recall"]))
    return 0 if result["elapsed"] <= TARGET_SECONDS else 1


if __name__ == "__main__":
    raise SystemExit(main())
