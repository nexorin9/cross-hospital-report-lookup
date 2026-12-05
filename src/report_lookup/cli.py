"""命令行入口。

子命令形状对照参考实现 `raganything/batch_parser.py:636 main()` 的 argparse
（paths / --output / --workers / --timeout / --dry-run / --incremental），
竖切阶段实现 `run`：输入一个目录，产出字段表与四态汇总；
任务 3 增加 `render`：渲染导出包的静态 HTML 骨架（只搭视觉容器，不接业务逻辑）。

后续任务补齐：scan（列待处理文件）/ submit（幂等回写 confirmed）/ report（汇总与拒判清单）。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import List, Sequence

from .ingest.dir_adapter import scan_directory
from .orchestrator.batch import BatchSummary, run_batch
from .pack.html_pack import sample_batch, write_pack

FIELD_COLUMNS = (
    "report_id",
    "name",
    "value",
    "unit",
    "ref_range",
    "file",
    "page",
    "block_id",
    "snippet",
    "status",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m report_lookup",
        description="外院检查报告调阅：把共享目录里的外院报告批量跑成带出处的字段表",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="跑批：解析外院报告，产出字段表与四态汇总")
    run.add_argument("--input", "-i", required=True, help="输入目录（共享目录投递形态）")
    run.add_argument("--out", "-o", default="out", help="输出目录（默认 out/）")
    run.add_argument("--json", action="store_true", help="把汇总以 JSON 打到标准输出")

    scan = sub.add_parser("scan", help="列出待处理文件（只列不解析）")
    scan.add_argument("--input", "-i", required=True, help="输入目录")
    scan.add_argument("--json", action="store_true", help="机器可读输出")

    submit = sub.add_parser("submit", help="幂等回写 confirmed 字段到区域平台")
    submit.add_argument("--input", "-i", required=True, help="已确认字段的导包目录（含 confirmed.json）")
    submit.add_argument("--out", "-o", default="out", help="回写结果目录")
    submit.add_argument("--json", action="store_true", help="机器可读输出")

    report = sub.add_parser("report", help="四态汇总与拒判清单（读 summary.json）")
    report.add_argument("--input", "-i", required=True, help="跑批输出目录（含 summary.json）")
    report.add_argument("--json", action="store_true", help="机器可读输出")

    render = sub.add_parser("render", help="渲染导出包静态 HTML 骨架预览")
    render.add_argument(
        "--fixture",
        required=True,
        help="样例目录：只取文件计数用于批次头，不解析内容",
    )
    render.add_argument(
        "--out",
        "-o",
        default="out/preview.html",
        help="输出 HTML 路径（默认 out/preview.html）",
    )
    return parser


def write_fields_csv(path: Path, summary: BatchSummary) -> int:
    """写出字段级 CSV，返回数据行数（不含表头）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        # 产物 CSV 只落任务 1 约定的 10 列；模型扩展列不进字段表（脱敏裁剪同口径）。
        writer = csv.DictWriter(handle, fieldnames=list(FIELD_COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for document in summary.documents:
            for item in document.fields:
                writer.writerow(item.as_row())
                rows += 1
    return rows


def write_summary_json(path: Path, summary: BatchSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(summary.as_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def cmd_run(args: argparse.Namespace) -> int:
    files = scan_directory(Path(args.input))
    summary = run_batch(files)

    out_dir = Path(args.out)
    csv_path = out_dir / "fields.csv"
    summary_path = out_dir / "summary.json"
    rows = write_fields_csv(csv_path, summary)
    write_summary_json(summary_path, summary)
    # 任务 13：Markdown 调阅包（字段 + 出处 + 依据条号 + 四态分布条）
    from .pack.markdown_pack import write_markdown
    # DocumentResult 带 report_id/fields/rejected，直接作为 Markdown 视图来源
    write_markdown(
        out_dir / "调阅包.md",
        summary.documents,  # type: ignore[arg-type]
        summary.as_dict(),
    )
    # 任务 56：结构化运行日志（--json 可解析，含错误码计数）
    error_counts: dict = {}
    for doc in summary.documents:
        if doc.error_code:
            error_counts[doc.error_code] = error_counts.get(doc.error_code, 0) + 1
    log_payload = summary.as_dict()
    log_payload["error_code_counts"] = error_counts
    log_payload["csv_rows"] = rows
    (out_dir / "run.log.json").write_text(
        json.dumps(log_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if args.json:
        print(json.dumps(summary.as_dict(), ensure_ascii=False, indent=2))
    else:
        print("外院检查报告调阅 · 跑批汇总")
        print("  输入目录      : %s" % args.input)
        print("  文件总数      : %d" % summary.total)
        print("  成功 / 失败 / 跳过 / 拒判 : %d / %d / %d / %d"
              % (summary.successful, summary.failed, summary.skipped, summary.rejected))
        print("  抽取字段行数  : %d" % rows)
        print("  耗时          : %.3f 秒" % summary.processing_time)
        print("  字段表        : %s" % csv_path)
        print("  调阅包(Markdown): %s" % (out_dir / "调阅包.md"))
        print("  汇总          : %s" % summary_path)
        for document in summary.documents:
            if document.status != "success":
                print("  [%s] %s — %s %s"
                      % (document.status, document.file_name, document.error_code, document.message))

    return 0


def cmd_render(args: argparse.Namespace) -> int:
    """渲染导出包静态 HTML 骨架（只数样例目录的文件，不解析内容）。"""
    fixture = Path(args.fixture)
    if not fixture.exists():
        raise FileNotFoundError("样例目录不存在：%s" % fixture)
    if not fixture.is_dir():
        raise NotADirectoryError("样例路径不是目录：%s" % fixture)

    file_count = sum(1 for entry in fixture.iterdir() if entry.is_file())
    batch = sample_batch(file_count=file_count, source_dir=str(fixture))
    out_path = write_pack(Path(args.out), batch)

    print("外院检查报告调阅 · 导出包骨架预览")
    print("  样例目录      : %s" % fixture)
    print("  目录文件数    : %d" % file_count)
    print("  静态样例字段  : %d 行" % len(batch.rows))
    print("  静态样例拒判  : %d 条" % len(batch.rejected))
    print("  导出包        : %s" % out_path)
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    """列出待处理文件（只列不解析）。"""
    files = scan_directory(Path(args.input))
    rows = [
        {"file": f.display_name, "sha256": f.source_sha256, "size": f.size, "suffix": f.suffix}
        for f in files
    ]
    if args.json:
        print(json.dumps({"total": len(rows), "files": rows}, ensure_ascii=False, indent=2))
    else:
        print("外院检查报告调阅 · 待处理文件 %d 份" % len(rows))
        for row in rows:
            print("  %s  (%s, %d B)" % (row["file"], row["sha256"][:12], row["size"]))
    return 0


def cmd_submit(args: argparse.Namespace) -> int:
    """幂等回写 confirmed 字段。默认走本地协议面（无真实凭据时显式拒绝对外发）。"""
    import os
    from .config import Settings, MissingCredential
    from .models import ReportDocument, Field
    from .publish.client import PublishClient
    from .publish.idempotency import idempotency_key

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    confirmed_path = Path(args.input) / "confirmed.json"
    if not confirmed_path.exists():
        print("缺少 confirmed.json：%s" % confirmed_path, file=sys.stderr)
        return 2

    settings = Settings.from_env()
    # 凭据缺失 → 显式非零退出，不降级到本地样例跑假成功（spec.md）
    if not settings.region_platform_base_url or not settings.region_platform_token:
        print("缺少凭据：region_platform_base_url / region_platform_token（显式退出，不降级）", file=sys.stderr)
        return 3

    data = json.loads(confirmed_path.read_text(encoding="utf-8"))
    documents = []
    for row in data.get("fields", []):
        if row.get("status") != "confirmed":
            continue  # 闸门：只提交 confirmed
        documents.append(ReportDocument(
            report_id=row.get("report_id", ""),
            source_sha256=row.get("source_sha256", ""),
            fields=[Field(
                report_id=row.get("report_id", ""),
                name=row.get("name", ""),
                value=row.get("value", ""),
                status="confirmed",
            )],
        ))

    client = PublishClient(settings.region_platform_base_url, settings.region_platform_token,
                           timeout=settings.model_timeout)
    results = []
    for doc in documents:
        result = client.submit(doc, doc.source_sha256, settings.model_name, "v1.0.0")
        results.append({"report_id": doc.report_id, **result})
    payload = {"submitted": len(results), "results": results}
    (out_dir / "submit-result.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("外院检查报告调阅 · 回写完成 %d 条（结果：%s）" % (len(results), out_dir / "submit-result.json"))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    """四态汇总与拒判清单（读 summary.json）。"""
    summary_path = Path(args.input) / "summary.json"
    if not summary_path.exists():
        print("缺少 summary.json：%s" % summary_path, file=sys.stderr)
        return 2
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    rejected = [
        {"report_id": d.get("report_id"), "file": d.get("file_name"),
         "error_code": d.get("error_code"), "message": d.get("message")}
        for d in data.get("documents", [])
        if d.get("status") in ("rejected", "failed")
    ]
    payload = {
        "total": data.get("total", 0),
        "successful": data.get("successful", 0),
        "failed": data.get("failed", 0),
        "skipped": data.get("skipped", 0),
        "rejected": data.get("rejected", 0),
        "rejected_list": rejected,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("外院检查报告调阅 · 四态汇总")
        print("  成功/失败/跳过/拒判：%d/%d/%d/%d" % (
            payload["successful"], payload["failed"], payload["skipped"], payload["rejected"]))
        print("  拒判清单：")
        for item in rejected:
            print("  [%s] %s — %s" % (item["error_code"], item["file"], item["message"]))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return cmd_run(args)
        if args.command == "render":
            return cmd_render(args)
        if args.command == "scan":
            return cmd_scan(args)
        if args.command == "submit":
            return cmd_submit(args)
        if args.command == "report":
            return cmd_report(args)
    except FileNotFoundError as exc:
        print("输入不存在：%s" % exc, file=sys.stderr)
        return 2
    except NotADirectoryError as exc:
        print("输入不是目录：%s" % exc, file=sys.stderr)
        return 2
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
