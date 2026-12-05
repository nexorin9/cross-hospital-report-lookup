"""领域模型：报告文档、字段、出处、拒判项、模型调用与判定结果。

平台侧权威键是双键：`report_id`（区域平台分配）+ `source_sha256`（文件内容指纹）。
本产品本地不落患者可识别明细 —— 字段只带 report_id、块 id、页码与原文片段，
患者关联由平台按 report_id 反查。

所有判定状态、错误码在 `verify/refuse.py` 与 `model/errors.py` 集中定义；
本文件只承载数据结构与 as_row / as_dict 序列化，不含业务判定。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Citation:
    """字段级出处：文件 · 页 · 块类型 · 块 id · 原文片段。

    candidate_pages 记录候选页集合：size != 1 即 ambiguous 拒判（不出值）。
    """

    file: str
    page: Optional[int]
    block_type: str
    block_id: str
    snippet: str
    candidate_pages: List[int] = field(default_factory=list)

    def as_row(self) -> Dict[str, object]:
        return {
            "file": self.file,
            "page": self.page,
            "block_type": self.block_type,
            "block_id": self.block_id,
            "snippet": self.snippet,
        }

    def as_dict(self) -> Dict[str, object]:
        data = self.as_row()
        data["candidate_pages"] = list(self.candidate_pages)
        return data


@dataclass
class Field:
    """一个抽取出来的字段（外院报告上已经写着的项目与结论）。

    value 为空即"不出值"：ambiguous / unavailable 等拒判态保留出处候选但不清空出处。
    raw_value 保留原文值，normalized_value 是归一后的标准值（任务 19）。
    """

    report_id: str
    name: str
    value: str
    unit: str = ""
    ref_range: str = ""
    status: str = "extracted"
    citation: Optional[Citation] = None
    raw_value: str = ""
    normalized_value: str = ""
    code: str = ""            # 诊断 / 操作编码（结构层校验对象）
    dictionary_hit: str = ""  # 字典命中档：in_dict / pending / deprecated / ""
    conclusion: str = ""      # 结论归位后的统一字段值（任务 8）
    basis: str = ""           # 依据条号（医保发〔2019〕55号 / 国务院令735号）
    conflict: bool = False    # 业务一致性冲突（任务 20）
    near_text: str = ""       # 值↔片段不一致时片段中的近似表述（任务 27）
    error_code: str = ""

    def as_row(self) -> Dict[str, object]:
        cit = self.citation.as_row() if self.citation else {}
        row = {
            "report_id": self.report_id,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "ref_range": self.ref_range,
            "file": cit.get("file", ""),
            "page": cit.get("page", ""),
            "block_id": cit.get("block_id", ""),
            "snippet": cit.get("snippet", ""),
            "status": self.status,
        }
        # 扩展列（白名单裁剪时按产物列子集选取）
        row.update(
            {
                "raw_value": self.raw_value,
                "normalized_value": self.normalized_value,
                "code": self.code,
                "dictionary_hit": self.dictionary_hit,
                "conclusion": self.conclusion,
                "basis": self.basis,
                "conflict": "true" if self.conflict else "false",
                "near_text": self.near_text,
                "error_code": self.error_code,
            }
        )
        return row

    def as_dict(self) -> Dict[str, object]:
        return {
            "report_id": self.report_id,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "ref_range": self.ref_range,
            "status": self.status,
            "citation": self.citation.as_dict() if self.citation else None,
            "basis": self.basis,
        }


@dataclass
class Rejected:
    """拒判项：宁可不出值，也不给一个说不清出处的值。"""

    report_id: str
    name: str
    reason: str
    error_code: str
    citation: Optional[Citation] = None
    candidate_pages: List[int] = field(default_factory=list)

    def as_dict(self) -> Dict[str, object]:
        return {
            "report_id": self.report_id,
            "name": self.name,
            "reason": self.reason,
            "error_code": self.error_code,
            "citation": self.citation.as_dict() if self.citation else None,
            "candidate_pages": list(self.candidate_pages),
        }


@dataclass
class ModelCall:
    """一次模型调用的可审计元数据（任务 40）。

    七项：ts / model / prompt_version / block_ids / latency_ms / tokens / result_hash。
    tolerant_level 记录三级容错采用的级别（任务 41）。
    """

    ts: str
    model: str
    prompt_version: str
    block_ids: List[str] = field(default_factory=list)
    latency_ms: int = 0
    tokens: int = 0
    result_hash: str = ""
    tolerant_level: str = "strict"

    def as_dict(self) -> Dict[str, object]:
        return {
            "ts": self.ts,
            "model": self.model,
            "prompt_version": self.prompt_version,
            "block_ids": list(self.block_ids),
            "latency_ms": self.latency_ms,
            "tokens": self.tokens,
            "result_hash": self.result_hash,
            "tolerant_level": self.tolerant_level,
        }


@dataclass
class Verdict:
    """字段级判定结果（判定内核 verify/ 的输出）。"""

    case_id: str
    field_name: str
    outcome: str            # pass / reject / ambiguous / conflict
    expected: str
    actual: str
    basis: str = ""
    rule: str = ""
    error_code: str = ""

    def as_dict(self) -> Dict[str, object]:
        return {
            "case_id": self.case_id,
            "field_name": self.field_name,
            "outcome": self.outcome,
            "expected": self.expected,
            "actual": self.actual,
            "basis": self.basis,
            "rule": self.rule,
            "error_code": self.error_code,
        }


@dataclass
class ReportDocument:
    """一份外院报告的内部结构。三种取数形态（正式接口 / 文件投递 / 只读视图）都产出它。"""

    report_id: str
    org_id: str = ""
    org_name: str = ""
    file_name: str = ""
    file_path: str = ""
    report_kind: str = ""
    source_sha256: str = ""
    uploaded_at: str = ""
    link_status: str = "unlinked"  # linked / unlinked：没有 manifest 时不猜 report_id
    status: str = "extracted"
    parse_status: str = "success"   # success / unavailable / no_text_layer / parse_failed
    fields: List[Field] = field(default_factory=list)
    rejected: List[Rejected] = field(default_factory=list)
    model_calls: List[ModelCall] = field(default_factory=list)
    prompt_version: str = ""
    redaction_count: int = 0        # 脱敏遮蔽条数（进运行清单，不含原文）
    error_code: str = ""
    message: str = ""

    def as_dict(self) -> Dict[str, object]:
        return {
            "report_id": self.report_id,
            "org_id": self.org_id,
            "org_name": self.org_name,
            "file_name": self.file_name,
            "report_kind": self.report_kind,
            "source_sha256": self.source_sha256,
            "uploaded_at": self.uploaded_at,
            "link_status": self.link_status,
            "status": self.status,
            "parse_status": self.parse_status,
            "prompt_version": self.prompt_version,
            "redaction_count": self.redaction_count,
            "error_code": self.error_code,
            "fields": [f.as_dict() for f in self.fields],
            "rejected": [r.as_dict() for r in self.rejected],
            "model_calls": [c.as_dict() for c in self.model_calls],
        }
