"""拒判四态框架与稳定错误码（任务 6 / 23）。

四态：
- ambiguous     候选页不一致 / 值↔片段不符 —— 对齐源 utils.py:437「歧义不产猜测」；
- unavailable   模型或解析不可达 / 熔断打开；
- no_text_layer 扫描件无文本层；
- parse_failed  版式解析异常（含加密件）。

每态配稳定错误码与中文文案。触发时字段值为空、状态推进到该态，不保留半成品值；
失败**不静默改数据**（不把状态误推进到 confirmed / written_back，不改字段值）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class RefuseSpec:
    state: str
    error_code: str
    message: str


REFUSE_TABLE: Dict[str, RefuseSpec] = {
    "ambiguous": RefuseSpec("ambiguous", "AMBIGUOUS", "出处或值无法唯一定位，拒判不猜"),
    "unavailable": RefuseSpec("unavailable", "UNAVAILABLE", "模型或解析服务不可达，暂不产出字段"),
    "no_text_layer": RefuseSpec("no_text_layer", "NO_TEXT_LAYER", "扫描件无文本层，需 OCR 或人工补录"),
    "parse_failed": RefuseSpec("parse_failed", "PARSE_FAILED", "版式解析失败（含加密件），进人工清单"),
}

# 稳定错误码 → 态（供产物与导出包拒判清单按码汇总）
ERROR_CODE_TO_STATE = {spec.error_code: state for state, spec in REFUSE_TABLE.items()}


def spec_for(state: str) -> RefuseSpec:
    if state not in REFUSE_TABLE:
        raise KeyError("未知拒判态：%s" % state)
    return REFUSE_TABLE[state]


def trigger(state: str, detail: str = "") -> Dict[str, str]:
    """触发一个拒判态，返回可写进产物 / 拒判清单的稳定结构。

    字段值为空 —— 调用方据此清空字段 value，不保留半成品。
    """
    spec = spec_for(state)
    return {
        "state": spec.state,
        "error_code": spec.error_code,
        "message": spec.message + (("：" + detail) if detail else ""),
        "value": "",  # 拒判不出值
    }


# ---- 任务 23：三态触发器（ambiguous 由 citation 层负责）----

def trigger_unavailable(detail: str = "") -> Dict[str, str]:
    """网关不可达 / 熔断打开 → unavailable。"""
    return trigger("unavailable", detail)


def trigger_no_text_layer(detail: str = "") -> Dict[str, str]:
    """后端探测无文本层 → no_text_layer。"""
    return trigger("no_text_layer", detail)


def trigger_parse_failed(detail: str = "") -> Dict[str, str]:
    """版式解析异常 / 加密件 → parse_failed。"""
    return trigger("parse_failed", detail)


def all_states() -> Dict[str, RefuseSpec]:
    return dict(REFUSE_TABLE)
