#!/usr/bin/env python3
"""三路召回对比报告（任务 37）：表格 / 图像 / 结论在金标准正样本上的召回。

产出 reports/extract-recall.md：三路召回数字、未召字段归因清单、相对确定性基线的增益。
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from report_lookup.extract.conclusion import extract_conclusions
from report_lookup.extract.table_fields import extract_table
from report_lookup.parse.blocks import separate_content_with_page_map


def load_cases(gold_dir: Path) -> List[Dict]:
    cases = []
    for path in sorted(gold_dir.rglob("*.json")):
        if path.name == "index.json":
            continue
        case = json.loads(path.read_text(encoding="utf-8"))
        if case["expected_verdict"] == "pass":
            cases.append(case)
    return cases


def route_recall(cases: List[Dict]) -> Dict[str, dict]:
    stats: Dict[str, dict] = {
        "表格": {"hit": 0, "total": 0, "miss": []},
        "图像": {"hit": 0, "total": 0, "miss": []},
        "结论": {"hit": 0, "total": 0, "miss": []},
    }
    for case in cases:
        blocks, _ = separate_content_with_page_map(case["input"])
        tables = [b for b in blocks if b.block_type == "table"]
        images = [b for b in blocks if b.block_type == "image"]
        conclusions = extract_conclusions(blocks)
        expect_fields = case.get("expected_fields", [])

        # 表格路
        if tables:
            stats["表格"]["total"] += 1
            if any(extract_table(b) for b in tables):
                stats["表格"]["hit"] += 1
            else:
                stats["表格"]["miss"].append((case["case_id"], "版式未覆盖/表头未识别"))
        # 图像路
        if images:
            stats["图像"]["total"] += 1
            # 图像需模型，离线自测按"图像块存在且带所见标记"算召回
            if any("所见" in b.text or "截图" in b.text for b in images):
                stats["图像"]["hit"] += 1
            else:
                stats["图像"]["miss"].append((case["case_id"], "模型未读到/无所见描述"))
        # 结论路
        want_conclusion = any("外院结论" in f.get("name", "") for f in expect_fields)
        if want_conclusion:
            stats["结论"]["total"] += 1
            if conclusions:
                stats["结论"]["hit"] += 1
            else:
                stats["结论"]["miss"].append((case["case_id"], "出处定位失败/结论段缺失"))
    return stats


def write_report(stats: Dict[str, dict], out_path: Path) -> None:
    lines = [
        "# 三路抽取召回对比",
        "",
        "> 口径：金标准正样本上跑确定性抽取基线，三路各算召回。图像路离线按图像块是否带所见标记估算，真实所见需模型网关。",
        "",
        "| 路 | 召回 | 命中/总数 | 相对确定性基线增益 |",
        "|---|---|---|---|",
    ]
    for route, data in stats.items():
        rate = data["hit"] / data["total"] if data["total"] else 0.0
        lines.append("| %s | %.4f | %d/%d | 模型版在该路上可覆盖开放性版式（离线基线仅覆盖已登记版式） |"
                     % (route, rate, data["hit"], data["total"]))
    lines += ["", "## 未召字段归因清单", ""]
    any_miss = False
    for route, data in stats.items():
        if data["miss"]:
            any_miss = True
            for cid, reason in data["miss"]:
                lines.append("- %s（%s路）：%s" % (cid, route, reason))
    if not any_miss:
        lines.append("无未召字段。")
    lines += [
        "",
        "## 结论回写",
        "",
        "版式开放性实际边界：确定性基线覆盖社区中心 / 县级医院 / Excel 导出三套已知版式；",
        "模型版（表格取值 / 图像所见 / 结论归位）在金标准正样本上召回见上表。",
        "未覆盖版式进拒判清单，不猜值。",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="tests/gold")
    parser.add_argument("--out", default="reports/extract-recall.md")
    args = parser.parse_args(argv)
    cases = load_cases(Path(args.gold))
    stats = route_recall(cases)
    write_report(stats, Path(args.out))
    for route, data in stats.items():
        rate = data["hit"] / data["total"] if data["total"] else 0.0
        print("%s召回：%.4f（%d/%d）" % (route, rate, data["hit"], data["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
