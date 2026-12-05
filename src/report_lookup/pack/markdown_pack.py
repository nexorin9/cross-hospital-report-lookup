"""调阅包 Markdown（任务 13）：字段 + 出处 + 依据条号 + 四态分布条。

只读产物：不含患者可识别明细，字段裁剪按白名单。
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from ..models import ReportDocument


def distribution_line(summary: Dict[str, int]) -> str:
    total = summary.get("total", 0) or 0
    def pct(n): return "%.0f%%" % (100 * n / total) if total else "0%"
    parts = [
        "成功 %d (%s)" % (summary.get("successful", 0), pct(summary.get("successful", 0))),
        "跳过 %d (%s)" % (summary.get("skipped", 0), pct(summary.get("skipped", 0))),
        "失败 %d (%s)" % (summary.get("failed", 0), pct(summary.get("failed", 0))),
        "拒判 %d (%s)" % (summary.get("rejected", 0), pct(summary.get("rejected", 0))),
    ]
    return " | ".join(parts)


def render_markdown(documents: List[ReportDocument], summary: Dict[str, int], batch_date: str = "") -> str:
    lines = [
        "# 外院检查报告调阅包",
        "",
        "> 批次日期：%s　每条字段可回指「哪个文件第几页第几块」。" % batch_date,
        "",
        "## 四态分布",
        "",
        distribution_line(summary),
        "",
        "## 字段表",
        "",
        "| 项目 | 结果 | 单位 | 参考区间 | 出处（文件·页·块） | 状态 | 依据条号 |",
        "|---|---|---|---|---|---|---|",
    ]
    for doc in documents:
        for field in doc.fields:
            cit = field.citation
            ref = "%s · %s · %s" % (
                cit.file if cit else "", cit.page if cit and cit.page is not None else "-",
                cit.block_id if cit else "-",
            )
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                field.name, field.value, field.unit, field.ref_range,
                ref, field.status, field.basis,
            ))
    lines += ["", "## 拒判清单", ""]
    any_rejected = False
    for doc in documents:
        for rej in doc.rejected:
            any_rejected = True
            lines.append("- `%s` %s — %s（%s）" % (doc.report_id, rej.name, rej.reason, rej.error_code))
    if not any_rejected:
        lines.append("无拒判项。")
    lines += [
        "",
        "> 口径：只呈现「外院做过同项」的事实与依据条号；能否免做由医生判断，本调阅包不出诊断或治疗建议。",
        "",
    ]
    return "\n".join(lines)


def write_markdown(path: Path, documents: List[ReportDocument], summary: Dict[str, int], batch_date: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(documents, summary, batch_date), encoding="utf-8")
    return path
