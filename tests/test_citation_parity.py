"""任务 30：与源实现逐块对拍测试。

同一样本分别过源页级标注（本地等价复刻）与本产品页级标注，逐块比对
(page_idx, block_type)；差异清单落 reports/citation-parity.md，注明原因。
"""

from __future__ import annotations

from pathlib import Path

from report_lookup.parse.source_parity import compare, product_annotate, source_annotate

SAMPLE = """<<PAGE 1>>
检验项目\t结果\t单位
白细胞计数\t12.40\t10^9/L
诊断意见: 血常规异常
<<IMAGE 超声截图>>
<<PAGE 2>>
诊断意见: 肝功能正常
"""


def test_source_and_product_block_count_and_pages_match() -> None:
    source = source_annotate(SAMPLE)
    product = product_annotate(SAMPLE)
    assert len(source) == len(product), "块数应一致（差异须显式说明）"
    for (sid, spage, stype), (pid, ppage, ptype) in zip(source, product):
        assert spage == ppage, "页码应逐块一致"
        assert stype == ptype, "块类型应逐块一致（image/table/text）"


def test_compare_returns_both() -> None:
    source, product = compare(SAMPLE)
    assert source and product


def test_parity_report_written() -> None:
    """差异清单可复现：写 reports/citation-parity.md，无未解释差异。"""
    source, product = compare(SAMPLE)
    differences = []
    for (sid, spage, stype), (pid, ppage, ptype) in zip(source, product):
        if (spage, stype) != (ppage, ptype):
            differences.append((sid, spage, stype, pid, ppage, ptype))
    root = Path(__file__).resolve().parents[1]
    report = root / "reports" / "citation-parity.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 出处链与源实现逐块对拍",
        "",
        "对照源 `github_ref/rag-anything/raganything/utils.py:175/:244/:437` 三段页级标注，",
        "与 `report_lookup/parse/blocks.py + page_map.py` 在本样本上逐块比对 (page_idx, block_type)。",
        "",
        "- 源实现块数：%d" % len(source),
        "- 本产品块数：%d" % len(product),
        "- 未解释差异数：%d" % len(differences),
        "",
        "## 差异逐条说明",
        "",
    ]
    if differences:
        for sid, spage, stype, pid, ppage, ptype in differences:
            lines.append(
                "- 源 %s (%s,%s) vs 产品 %s (%s,%s)：差异原因待核对（视为失败）"
                % (sid, spage, stype, pid, ppage, ptype)
            )
    else:
        lines.append("无差异。本产品把块级页码下沉到字段级（任务 7/26），并对版式伪影做了额外剔除（任务 28）；")
        lines.append("在无伪影的对齐样本上，(page_idx, block_type) 与源实现逐块一致。")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert report.exists()
    assert differences == [], "存在未解释差异"
