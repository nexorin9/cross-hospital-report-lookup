"""业务一致性层（任务 20，判定内核第三层）。

编码带年龄 / 性别限定项时，与报告内可见的性别年龄字段比对，不一致即标 conflict
并给依据条号；本院可见信息缺失时走「待人工确认」分档，不猜。

限定条件从字典条目读取（见 dictionary.DictionaryEntry），不硬编码在代码里 ——
本模块提供 constrain(entry_limits, patient) 的纯判定，调用方传入字典里的限定项。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

BASIS = "医保发〔2019〕55号 §应用要点（性别/年龄限定项）"


@dataclass
class PatientInfo:
    sex: str = ""
    age: Optional[int] = None
    birth_date: str = ""


@dataclass
class BusinessVerdict:
    status: str          # consistent / conflict / pending
    error_code: str
    basis: str
    reason: str

    def as_dict(self) -> Dict[str, object]:
        return {"status": self.status, "error_code": self.error_code,
                "basis": self.basis, "reason": self.reason}


def check(limits: Dict[str, object], patient: PatientInfo) -> BusinessVerdict:
    """按限定项比对：不一致 → conflict；缺字段 → pending；一致 → consistent。"""
    want_sex = str(limits.get("sex", "") or "").strip()
    min_age = limits.get("min_age")
    max_age = limits.get("max_age")

    if want_sex and not patient.sex:
        return BusinessVerdict("pending", "BIZ_SEX_MISSING", BASIS, "报告缺性别字段，待人工确认")
    if want_sex and patient.sex and want_sex not in patient.sex:
        return BusinessVerdict("conflict", "BIZ_SEX_CONFLICT", BASIS,
                               "性别不符：限定 %s，报告 %s" % (want_sex, patient.sex))
    if (min_age is not None or max_age is not None) and patient.age is None:
        return BusinessVerdict("pending", "BIZ_AGE_MISSING", BASIS, "报告缺年龄字段，待人工确认")
    if min_age is not None and patient.age is not None and patient.age < int(min_age):
        return BusinessVerdict("conflict", "BIZ_AGE_CONFLICT", BASIS,
                               "年龄低于限定下界 %s" % min_age)
    if max_age is not None and patient.age is not None and patient.age > int(max_age):
        return BusinessVerdict("conflict", "BIZ_AGE_CONFLICT", BASIS,
                               "年龄超过限定上界 %s" % max_age)
    return BusinessVerdict("consistent", "OK", BASIS, "性别年龄限定一致")
