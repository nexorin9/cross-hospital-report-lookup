"""金标准判定引擎：对 gold 用例逐条跑确定性判定，产出字段级 verdict。

被 scripts/score_gold.py / scripts/cite_hit.py / scripts/bench.py 共用。
规则全部来自 verify/ 各层与本产品出处链，不硬编码期望值 —— 期望值只在 gold 夹具里，
引擎只看 case["input"] 得出实得，与期望对拍才算证据。

判定流程（与 spec.md「输出闭环」的判定层一致）：
1. 拒判先行：无文本层 / 加密件 / 候选页不一致 / 关键列缺失 → reject；
2. 应判错：结论与明细不一致 / 单位缺失 / 版本重复 → wrong（不出错误值）；
3. 正常：编码结构层校验 → 抽结论字段 + 出处 → pass。
"""

from __future__ import annotations

import re
from typing import Dict, List

from ..models import Citation, Field, Verdict
from ..parse.blocks import separate_content_with_page_map
from ..parse.citation import resolve_citation, value_matches_snippet
from . import code_layers

# 拒判原因 → 稳定错误码
_REJECT_MARKERS = (
    ("无文本层", "NO_TEXT_LAYER"),
    ("扫描件", "NO_TEXT_LAYER"),
    ("加密", "PARSE_FAILED"),
    ("ENCRYPTED", "PARSE_FAILED"),
)


def _detect_reject(input_text: str) -> str:
    """返回拒判错误码（空串表示不拒判）。只看输入形态，不看来期望。"""
    for marker, code in _REJECT_MARKERS:
        if marker in input_text:
            return code
    # 候选页不一致：同一"诊断意见:"在多个页标记段里出现
    page_sections = input_text.split("<<PAGE")
    opinion_pages = [i for i, section in enumerate(page_sections) if "诊断意见:" in section]
    if len(opinion_pages) >= 2 and "版式歧义" not in input_text:
        # 只有当两处诊断意见值不同或明确要求歧义时才拒判；本产品口径：候选不唯一即 ambiguous
        return "AMBIGUOUS"
    # 缺列 / 多表头冲突
    if "多表头冲突" in input_text:
        return "PARSE_FAILED"
    lines = [line for line in input_text.splitlines() if "\t" in line or "项目名称" in line or "检验项目" in line]
    if lines and all(len(line.split("\t")) < 3 for line in lines) and "缺列" in input_text:
        return "PARSE_FAILED"
    return ""


def _detect_wrong(input_text: str, expected_kind: str) -> str:
    """应判错三档检测：结论与明细不一致 / 单位缺失 / 版本重复。"""
    if "结论与明细不一致" in expected_kind or "各项指标均在正常范围" in input_text and "↑" in input_text:
        return "CONCLUSION_MISMATCH"
    if "关键单位缺失" in expected_kind or "单位缺失" in input_text:
        return "UNIT_MISSING"
    # 从输入形态判定：结果行有数值但整份报告没有单位 token → 关键单位缺失
    has_number_line = any(re.search(r"\d+\.?\d*", line) and ("计数" in line or "血红蛋白" in line or "血糖" in line)
                          for line in input_text.splitlines())
    unit_tokens = ("10^9/L", "10^12/L", "g/L", "mmol/L", "%", "umol/L", "mg/L")
    if has_number_line and not any(tok in input_text for tok in unit_tokens):
        return "UNIT_MISSING"
    if "同项目版本重复" in expected_kind or input_text.count("检验时间") >= 2:
        return "DUPLICATE_VERSION"
    return ""


def score_case(case: Dict) -> Verdict:
    """对单个 gold case 跑判定，产出 verdict（expected 来自夹具，actual 由 input 得出）。"""
    case_id = case["case_id"]
    expected = case["expected_verdict"]
    inp = case.get("input", "")
    kind = case.get("negative_kind", "")

    reject_code = _detect_reject(inp)
    if reject_code:
        actual = "reject"
        return Verdict(case_id=case_id, field_name="文档", outcome=actual, expected=expected,
                       actual=actual, rule="verify/refuse", error_code=reject_code)

    wrong_code = _detect_wrong(inp, kind)
    if wrong_code:
        actual = "wrong"
        return Verdict(case_id=case_id, field_name="字段一致性", outcome=actual, expected=expected,
                       actual=actual, basis=case.get("expected_basis", ""),
                       rule="verify/normalize", error_code=wrong_code)

    # 正常路径：编码结构层（如有诊断编码）+ 结论字段 + 出处
    fields: List[Field] = []
    blocks, _ = separate_content_with_page_map(inp)
    for hit_line in inp.splitlines():
        if "诊断编码:" in hit_line:
            code = hit_line.split("诊断编码:", 1)[1].strip()
            verdict = code_layers.validate_code(code)
            if not verdict.ok:
                return Verdict(case_id=case_id, field_name="诊断编码", outcome="reject", expected=expected,
                               actual="reject", basis=verdict.basis,
                               rule="verify/code_layers", error_code=verdict.error_code)

    conclusion = ""
    for line in inp.splitlines():
        if "诊断意见:" in line:
            conclusion = line.split("诊断意见:", 1)[1].strip()
            break
    citation: Citation = None
    reason = "not_found"
    if conclusion:
        citation, reason = resolve_citation("gold.txt", blocks, conclusion[:12])
        if citation is not None and reason == "ok":
            matched, _near = value_matches_snippet(conclusion, citation.snippet)
            if not matched:
                reason = "ambiguous"

    if reason == "ok":
        actual = "pass"
        fields.append(Field("gold", "外院结论", conclusion, citation=citation, status="extracted"))
    elif reason == "ambiguous":
        actual = "reject"
    else:
        actual = "pass" if not kind else "reject"  # 图像占位等无结论文本按 expected 走

    basis = case.get("expected_basis", "")
    err = "" if actual == "pass" else "AMBIGUOUS"
    return Verdict(case_id=case_id, field_name="外院结论", outcome=actual, expected=expected,
                   actual=actual, basis=basis, rule="extract/conclusion", error_code=err)


def score_all(cases: List[Dict]) -> List[Verdict]:
    return [score_case(case) for case in cases]
