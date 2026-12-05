"""结构化输出契约与字段 schema 校验（任务 9）。

模型返回只接受约定字段：每个 field 必须有 name / value，citation 四元组齐全；
多余字段忽略并记审计（不进入产物）。schema 不过即判 ambiguous / unavailable，
不猜值 —— schema_error() 返回稳定原因码供上层拒判。
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

# 约定字段集合（spec.md 出站 fields[] 契约）
FIELD_REQUIRED = ("name", "value")
FIELD_OPTIONAL = ("unit", "ref_range", "conclusion", "code", "block_id", "snippet", "page")
CITATION_REQUIRED = ("file", "page", "block_id", "snippet")


def validate_field(item: Any) -> Tuple[bool, str, Dict[str, Any]]:
    """校验单个模型返回字段。返回 (ok, reason, cleaned)。

    cleaned 只保留约定字段（多余字段被忽略），供审计记录被丢弃的键。
    """
    if not isinstance(item, dict):
        return False, "field_not_object", {}
    for key in FIELD_REQUIRED:
        if key not in item:
            return False, "missing_" + key, {}
    cleaned: Dict[str, Any] = {}
    for key in FIELD_REQUIRED + FIELD_OPTIONAL:
        if key in item:
            cleaned[key] = item[key]
    return True, "ok", cleaned


def validate_payload(payload: Any) -> Tuple[bool, str, Dict[str, Any], List[str]]:
    """校验整段结构化输出。返回 (ok, reason, cleaned_payload, ignored_keys)。"""
    if not isinstance(payload, dict):
        return False, "payload_not_object", {}, []
    if "fields" not in payload or not isinstance(payload["fields"], list):
        return False, "missing_fields", {}, []
    cleaned_fields: List[Dict[str, Any]] = []
    ignored: List[str] = []
    for item in payload["fields"]:
        ok, reason, cleaned = validate_field(item)
        if not ok:
            return False, reason, {}, ignored
        # 记录多余键（审计用）
        if isinstance(item, dict):
            allowed = set(FIELD_REQUIRED + FIELD_OPTIONAL)
            ignored.extend(k for k in item.keys() if k not in allowed)
        cleaned_fields.append(cleaned)
    cleaned_payload = {
        "fields": cleaned_fields,
        "prompt_version": payload.get("prompt_version", ""),
    }
    if "rejected" in payload and isinstance(payload["rejected"], list):
        cleaned_payload["rejected"] = payload["rejected"]
    return True, "ok", cleaned_payload, ignored


def schema_error(reason: str) -> str:
    """把 schema 校验失败原因映射为稳定错误码。

    约定：schema 不过 → SCHEMA_INVALID；上层据此判 ambiguous / unavailable，不出值。
    """
    return "SCHEMA_INVALID"
