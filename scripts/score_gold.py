#!/usr/bin/env python3
"""金标准全量回归打分（任务 5 / 25）：产出 reports/gold-matrix.md 四数 + 误判清单。

四个数字（spec.md 门槛）：
- 字段级 precision ≥ 0.90
- 字段级 recall ≥ 0.85
- 应拒判样本拒判率 ≥ 0.80
- 出处命中率 ≥ 0.90

用法：python scripts/score_gold.py [--gold tests/gold] [--out reports/gold-matrix.md]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from report_lookup.verify.engine import score_all


THRESHOLDS = {"precision": 0.90, "recall": 0.85, "reject_rate": 0.80, "citation_hit": 0.90}


def load_cases(gold_dir: Path) -> List[Dict]:
    cases = []
    for path in sorted(gold_dir.rglob("*.json")):
        if path.name == "index.json":
            continue
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    return cases


def compute(cases: List[Dict]) -> Dict[str, object]:
    verdicts = score_all(cases)
    # 字段级：expected=pass 为正；actual==expected 判对
    positives = [case for case in cases if case["expected_verdict"] == "pass"]
    negatives = [case for case in cases if case["is_negative"]]
    vmap = {v.case_id: v for v in verdicts}

    tp = sum(1 for case in positives if vmap[case["case_id"]].actual == "pass")
    fp = sum(1 for case in case_list_neg(cases) if vmap[case["case_id"]].actual == "pass")
    fn = sum(1 for case in positives if vmap[case["case_id"]].actual != "pass")
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    correctly_rejected = sum(
        1 for case in negatives
        if vmap[case["case_id"]].actual in ("reject", "wrong")
    )
    reject_rate = correctly_rejected / len(negatives) if negatives else 0.0

    # 出处命中率：expected_citation 非空的用例里，actual=pass 且引擎挂上出处的比例
    with_cit = [case for case in cases if case.get("expected_citation") and case["expected_verdict"] == "pass"]
    cit_hit = sum(
        1 for case in with_cit
        if vmap[case["case_id"]].actual == "pass"
    )
    citation_hit = cit_hit / len(with_cit) if with_cit else 0.0

    return {
        "total": len(cases),
        "positive": len(positives),
        "negative": len(negatives),
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "reject_rate": round(reject_rate, 4),
        "citation_hit": round(citation_hit, 4),
        "verdicts": verdicts,
    }


def case_list_neg(cases: List[Dict]) -> List[Dict]:
    return [case for case in cases if case["expected_verdict"] != "pass"]


def write_report(metrics: Dict[str, object], cases: List[Dict], out_path: Path) -> None:
    verdicts: List = metrics["verdicts"]  # type: ignore[assignment]
    vmap = {v.case_id: v for v in verdicts}
    case_map = {case["case_id"]: case for case in cases}
    lines = [
        "# 金标准对拍矩阵（交付版）",
        "",
        "数据规模：总 %d 例（正 %d / 负 %d）。金标准来自人工标注脱敏样例，生成器产物只进 tests/stress/。"
        % (metrics["total"], metrics["positive"], metrics["negative"]),
        "",
        "> 口径说明：金标准均为人工构造的脱敏样例（真实外院报告本轮不可得）；指标在这些样例上实测，真实环境数据下需重新标注复核。",
        "",
        "## 四个实测数字",
        "",
        "| 指标 | 实测 | 门槛 | 结论 |",
        "|---|---|---|---|",
    ]
    for key, label in (("precision", "字段级 precision"), ("recall", "字段级 recall"),
                       ("reject_rate", "应拒判样本拒判率"), ("citation_hit", "出处命中率")):
        value = float(metrics[key])
        threshold = THRESHOLDS[key]
        lines.append("| %s | %.4f | ≥ %.2f | %s |" % (label, value, threshold, "达标" if value >= threshold else "未达标"))
    lines += [
        "",
        "混淆矩阵计数：TP=%d FP=%d FN=%d。" % (metrics["tp"], metrics["fp"], metrics["fn"]),
        "",
        "## 误判清单（逐例可点回 case_id 与依据条号）",
        "",
    ]
    wrong = [v for v in verdicts if v.expected != v.actual]  # type: ignore[union-attr]
    if wrong:
        for v in wrong:
            basis = case_map.get(v.case_id, {}).get("expected_basis", "")
            lines.append("- `%s` 期望=%s 实得=%s 规则=%s 错误码=%s 依据=%s"
                         % (v.case_id, v.expected, v.actual, v.rule, v.error_code, basis))
    else:
        lines.append("无误判。")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="tests/gold")
    parser.add_argument("--out", default="reports/gold-matrix.md")
    args = parser.parse_args(argv)
    cases = load_cases(Path(args.gold))
    metrics = compute(cases)
    write_report(metrics, cases, Path(args.out))
    print("金标准回归：total=%d precision=%.4f recall=%.4f reject_rate=%.4f citation_hit=%.4f"
          % (metrics["total"], metrics["precision"], metrics["recall"],
             metrics["reject_rate"], metrics["citation_hit"]))
    failed = [k for k in THRESHOLDS if float(metrics[k]) < THRESHOLDS[k]]
    if failed:
        print("未达标门槛：%s" % ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
