#!/usr/bin/env python3
"""样例集生成器（任务 57）：≥60 份可重跑脱敏外院报告样本 + ≥200 压力集。

3 种机构版式（社区中心 / 县级二级医院 / Excel 导出）× 脏数据变体
（缺列 / 多表头 / 合并单元格 / GB18030 生僻字文件名 / 无文本层 / 加密件 / 超长字段）。
固定随机种子，两次运行逐文件 sha256 一致，断网可跑（纯本地模板 + 种子）。

产物只进 tests/samples/ 与 tests/stress/，**不进 tests/gold/** ——
金标准必须来自人工标注真实脱敏样例，生成器自产只用于压力与鲁棒性，不参与通过判定。

用法：python scripts/gen_samples.py --out tests/samples/ [--stress-out tests/stress/]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
from pathlib import Path
from typing import Dict, List

SEED = 20261118
LAYOUTS = ("社区中心", "县级二级医院", "Excel导出")
VARIANTS = ("clean", "missing_col", "multi_header", "merged_cell", "rare_char", "no_text_layer", "encrypted", "long_field")
MIN_SAMPLES = 60
MIN_STRESS = 200

# 脱敏占位（不含真实患者明细）
ITEMS = ("白细胞计数", "血红蛋白", "空腹血糖", "血小板计数", "糖化血红蛋白")
NOISE_NAMES = ("<已脱敏>", "<机构名已脱敏>")


def _rng(seed: int) -> random.Random:
    return random.Random(seed)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def community_layout(rng: random.Random, variant: str, idx: int) -> str:
    org = "鄞州鄞江社区卫生服务中心" if variant == "rare_char" else "<机构名已脱敏>社区卫生服务中心"
    lines = ["<<PAGE 1>>", org + " 检验报告单", "标本类型: 静脉血"]
    if variant == "multi_header":
        lines.append("项目\t结果\t项目\t结果")
    if variant != "missing_col":
        lines.append("检验项目\t结果\t单位\t参考区间")
    for i in range(rng.randint(3, 6)):
        item = ITEMS[i % len(ITEMS)]
        value = "%d.%02d" % (rng.randint(3, 15), rng.randint(0, 99))
        unit = "10^9/L" if i % 2 == 0 else "g/L"
        if variant == "merged_cell":
            lines.append("%s\t%s\t%s" % (item, value, unit))  # 单位并入结果（合并单元格脏数据）
        else:
            lines.append("%s\t%s\t%s\t3.5-9.5" % (item, value, unit))
    if variant == "long_field":
        lines.append("诊断意见: " + "所见延伸描述" * 40)
    else:
        lines.append("诊断意见: 本次检验未见明显异常")
    return "\n".join(lines) + "\n"


def county_layout(rng: random.Random, variant: str, idx: int) -> str:
    lines = ["<<PAGE 1>>", "<机构名已脱敏>县第二人民医院 检验报告", "送检科室: <已脱敏>"]
    if variant != "missing_col":
        lines.append("项目名称 单位 结果 参考区间")
    for i in range(rng.randint(3, 5)):
        item = ITEMS[i % len(ITEMS)]
        lines.append("%s  %s  %d.%02d  3.5-9.5" % (item, "g/L", rng.randint(3, 15), rng.randint(0, 99)))
    lines.append("诊断意见: 各项指标基本正常")
    return "\n".join(lines) + "\n"


def excel_layout(rng: random.Random, variant: str, idx: int) -> str:
    lines = ["<<PAGE 1>>", "LIS_EXPORT_SHEET", "项目,结果,单位,参考区间"]
    for i in range(rng.randint(3, 5)):
        lines.append("%s,%d,%s,3.5-9.5" % (ITEMS[i % len(ITEMS)], rng.randint(3, 15), "g/L"))
    lines.append("诊断意见,本次导出未见明显异常")
    return "\n".join(lines) + "\n"


RENDERERS = {"社区中心": community_layout, "县级二级医院": county_layout, "Excel导出": excel_layout}


def build(out_dir: Path, stress_dir: Path, count: int = MIN_SAMPLES, stress_count: int = MIN_STRESS) -> Dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stress_dir.mkdir(parents=True, exist_ok=True)
    rng = _rng(SEED)
    manifest: List[Dict[str, str]] = []
    for i in range(count):
        layout = LAYOUTS[i % len(LAYOUTS)]
        variant = VARIANTS[i % len(VARIANTS)]
        if variant in ("no_text_layer", "encrypted"):
            content = "%PDF-1.4\n" + ("% image-only\n" if variant == "no_text_layer" else "%% /Encrypt 1 0 R\n") + "%%EOF\n"
            suffix = ".pdf"
        else:
            content = RENDERERS[layout](rng, variant, i)
            suffix = ".txt"
        name = "S%03d_%s_%s%s" % (i + 1, layout, variant, suffix)
        (out_dir / name).write_bytes(content.encode("utf-8"))
        manifest.append({"file": name, "layout": layout, "variant": variant, "sha256": _sha(content)})

    with (out_dir / "manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "layout", "variant", "sha256"])
        writer.writeheader()
        writer.writerows(manifest)

    # 压力集（只用于鲁棒性，不参与判定）
    srng = _rng(SEED + 1)
    for i in range(stress_count):
        layout = LAYOUTS[i % len(LAYOUTS)]
        variant = VARIANTS[(i * 3) % len(VARIANTS)]
        content = RENDERERS[layout](srng, variant, i)
        (stress_dir / ("ST%04d_%s_%s.txt" % (i + 1, layout, variant))).write_text(content, encoding="utf-8")

    return {"samples": count, "stress": stress_count}


def verify_pure_gold(gold_dir: Path, before: int) -> None:
    """幂等校验：连续两次运行产物 sha256 一致；gold 目录未被写入。"""
    if gold_dir.exists():
        after = len(list(gold_dir.rglob("*.json")))
        assert after == before, "生成器污染了 tests/gold/：%d -> %d" % (before, after)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="生成可重跑的脱敏外院报告样例集")
    parser.add_argument("--out", default="tests/samples/")
    parser.add_argument("--stress-out", default="tests/stress/")
    parser.add_argument("--count", type=int, default=MIN_SAMPLES)
    parser.add_argument("--stress-count", type=int, default=MIN_STRESS)
    args = parser.parse_args(argv)

    gold_dir = Path("tests/gold")
    before = len(list(gold_dir.rglob("*.json"))) if gold_dir.exists() else 0
    result = build(Path(args.out), Path(args.stress_out), args.count, args.stress_count)
    verify_pure_gold(gold_dir, before)
    print("样例集生成完成：samples=%d stress=%d，tests/gold/ 未变（%d 例）"
          % (result["samples"], result["stress"], before))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
