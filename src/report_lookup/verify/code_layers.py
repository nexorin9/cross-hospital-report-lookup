"""编码结构层校验（任务 5，判定内核第一层）。

依据：`domain/dictionaries/医保编码规则_ICD与药品.md` §1–§3（医保发〔2019〕55号附件）：
- ICD-10 医保版疾病诊断：6 位 = 1 位大写字母 + 2 位数字类目 + 1 位亚目 + 2 位延拓；
  章节归属 A00-Z99 + 特殊 U 章；
- 手术操作 ICD-9-CM-3 医保版：6 位纯数字；
- 中医诊断（95 国标）：6 位数字 + 大写字母组合。

结构不合格直接判失败不猜；错误码与依据随判定输出可追溯。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional

BASIS = "医保发〔2019〕55号附件 §1–§3（医保编码规则_ICD与药品.md）"

# ICD-10 类目首字母章节骨架（A-T 为疾病章，U 为特殊目的章，V-Y 损伤中毒，Z 健康状态）
_ICD_FIRST_LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
_ICD10_RE = re.compile(r"^[A-Z]\d{5}$")  # 1 字母(含U特殊目的章) + 5 数字，共 6 位
# 手术操作：6 位纯数字
_OP_RE = re.compile(r"^\d{6}$")
# 中医诊断：6 位数字 + 大写字母组合
_TCM_RE = re.compile(r"^[0-9A-Z]{6}$")


@dataclass
class CodeVerdict:
    code: str
    kind: str           # icd10 / operation / tcm / unknown
    ok: bool
    error_code: str
    reason: str
    basis: str = BASIS

    def as_dict(self) -> Dict[str, object]:
        return {
            "code": self.code, "kind": self.kind, "ok": self.ok,
            "error_code": self.error_code, "reason": self.reason, "basis": self.basis,
        }


def guess_kind(code: str, hint: str = "") -> str:
    """按提示或形态猜编码种类（结构层只用形态，不做字典匹配）。"""
    if hint in ("icd10", "operation", "tcm"):
        return hint
    code = (code or "").strip().upper()
    if _OP_RE.match(code):
        return "operation"  # 纯数字 6 位优先判手术操作
    if _ICD10_RE.match(code):
        return "icd10"
    if _TCM_RE.match(code):
        return "tcm"
    return "unknown"


def validate_code(code: str, hint: str = "") -> CodeVerdict:
    """结构合法性：位数 + 字符集 + 章节归属。结构不合格直接判失败不猜。"""
    raw = (code or "").strip()
    kind = guess_kind(raw, hint)

    if not raw:
        return CodeVerdict(raw, "unknown", False, "CODE_EMPTY", "编码为空", BASIS)
    if len(raw) != 6:
        return CodeVerdict(raw, kind, False, "CODE_LENGTH", "编码应为 6 位，实得 %d 位" % len(raw), BASIS)

    if kind == "operation":
        if _OP_RE.match(raw):
            return CodeVerdict(raw, kind, True, "OK", "手术操作编码结构合法", BASIS)
        return CodeVerdict(raw, kind, False, "CODE_CHARSET", "手术操作编码应为 6 位纯数字", BASIS)

    if kind == "icd10":
        if not _ICD10_RE.match(raw):
            return CodeVerdict(raw, kind, False, "CODE_CHARSET", "ICD-10 应为 1 字母+5 数字", BASIS)
        if raw[0] not in _ICD_FIRST_LETTERS:
            return CodeVerdict(raw, kind, False, "CODE_CHAPTER", "章节首字母非法", BASIS)
        return CodeVerdict(raw, kind, True, "OK", "ICD-10 结构合法", BASIS)

    if kind == "tcm":
        if _TCM_RE.match(raw):
            return CodeVerdict(raw, kind, True, "OK", "中医诊断编码结构合法", BASIS)
        return CodeVerdict(raw, kind, False, "CODE_CHARSET", "中医编码应为数字+大写字母", BASIS)

    return CodeVerdict(raw, "unknown", False, "CODE_CHARSET", "编码字符集非法", BASIS)


def chapter_of(code: str) -> Optional[str]:
    """ICD-10 类目章节（首字母），供误判归因。"""
    code = (code or "").strip().upper()
    if _ICD10_RE.match(code):
        return code[0]
    return None
