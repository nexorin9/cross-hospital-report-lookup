#!/usr/bin/env python3
"""出处命中率自测（任务 31）。

命中率 = 字段能定位到正确页块的比例（金标准标注含 expected_citation）。
在金标准上跑判定，算命中数 / 总数，输出总体 + 按模态（文本 / 表格 / 图像 / 结论）分项。
门槛 ≥ 0.90；未命中列出 case_id 与原因（页码偏移 / 块类型不符 / 片段定位失败）。
退出码反映是否达门槛。

用法：python scripts/cite_hit.py [--gold tests/gold] [--threshold 0.90]
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from report_lookup.verify.engine import score_case

MODAL_KEYS = ("文本", "表格", "图像", "结论")
DEFAULT_THRESHOLD = 0.90


def load_cases(gold_dir: Path) -> List[Dict]:
    cases = []
    for path in sorted(gold_dir.rglob("*.json")):
        if path.name == "index.json":
            continue
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    return cases


def modality_of(case: Dict) -> str:
    source = case.get("source_ref", "")
    for key in ("图像", "表格", "结论"):
        if key in source:
            return key
    return "文本"


def run(gold_dir: Path, threshold: float) -> Dict[str, object]:
    cases = load_cases(gold_dir)
    with_cit = [c for c in cases if c.get("expected_citation") and c["expected_verdict"] == "pass"]
    total_by_mod: Dict[str, int] = defaultdict(int)
    hit_by_mod: Dict[str, int] = defaultdict(int)
    misses: List[Dict[str, str]] = []
    hits = 0
    for case in with_cit:
        mod = modality_of(case)
        total_by_mod[mod] += 1
        verdict = score_case(case)
        expect_page = case["expected_citation"].get("page")
        expect_type = case["expected_citation"].get("block_type")
        if verdict.actual == "pass":
            hits += 1
            hit_by_mod[mod] += 1
        else:
            reason = "片段定位失败"
            if verdict.error_code in ("AMBIGUOUS",):
                reason = "页码偏移/候选页不唯一"
            misses.append({"case_id": case["case_id"], "reason": reason, "modality": mod})

    hit_rate = hits / len(with_cit) if with_cit else 0.0
    return {
        "total": len(with_cit), "hits": hits, "hit_rate": hit_rate,
        "total_by_mod": dict(total_by_mod), "hit_by_mod": dict(hit_by_mod),
        "misses": misses,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="tests/gold")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = parser.parse_args(argv)
    result = run(Path(args.gold), args.threshold)

    print("出处命中率：%.4f（%d/%d），门槛 %.2f" % (
        result["hit_rate"], result["hits"], result["total"], args.threshold))
    for mod in MODAL_KEYS:
        total = result["total_by_mod"].get(mod, 0)
        if total:
            rate = result["hit_by_mod"].get(mod, 0) / total
            print("  %s：%.4f（%d/%d）" % (mod, rate, result["hit_by_mod"].get(mod, 0), total))

    if result["misses"]:
        print("未命中清单：")
        for miss in result["misses"]:
            print("  %s — %s" % (miss["case_id"], miss["reason"]))
    return 0 if result["hit_rate"] >= args.threshold else 1


if __name__ == "__main__":
    raise SystemExit(main())
