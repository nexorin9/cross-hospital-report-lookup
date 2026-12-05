"""出站写客户端（任务 12 / 24 / 52）。

POST {region_platform_base_url}/api/v1/shared-reports/{report_id}/extractions，
Authorization: Bearer + Idempotency-Key 头；请求体字段规范与 spec.md 逐字段一致。
平台 409 视为幂等 no-op（不是错误）；extraction_id 记入运行清单。
出站载荷只带白名单字段（脱敏裁剪，无患者可识别明细）。

POST 可注入（测试用替身）；默认用标准库 urllib 真实出站。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable, Dict, List, Optional, Tuple

from ..models import ReportDocument
from .idempotency import idempotency_key

PAYLOAD_KEYS = ("report_id", "source_sha256", "parse_status", "fields", "rejected", "model_calls", "prompt_version")
FIELD_KEYS = ("name", "value", "unit", "ref_range", "conclusion", "code", "dictionary_hit", "status", "citation", "basis")


def default_http_post(url: str, headers: Dict[str, str], body: str, timeout: float) -> Tuple[int, str]:
    request = urllib.request.Request(url, data=body.encode("utf-8"), method="POST", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def build_payload(doc: ReportDocument) -> Dict[str, object]:
    """按 spec.md 字段规范构造出站载荷 + 白名单裁剪。"""
    fields = []
    for f in doc.fields:
        item = {k: getattr(f, k) for k in FIELD_KEYS if hasattr(f, k)}
        item["citation"] = f.citation.as_dict() if f.citation else None
        fields.append(item)
    payload = {
        "report_id": doc.report_id,
        "source_sha256": doc.source_sha256,
        "parse_status": doc.parse_status,
        "fields": fields,
        "rejected": [r.as_dict() for r in doc.rejected],
        "model_calls": [c.as_dict() for c in doc.model_calls],
        "prompt_version": doc.prompt_version,
    }
    return {k: payload[k] for k in PAYLOAD_KEYS}


class PublishClient:
    def __init__(self, base_url: str, token: str, timeout: float = 30.0,
                 http_post: Optional[Callable] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.post = http_post or default_http_post
        self.write_count = 0

    def submit(self, doc: ReportDocument, source_sha256: str, model: str, prompt_version: str) -> Dict[str, object]:
        key = idempotency_key(source_sha256, model, prompt_version)
        url = "%s/api/v1/shared-reports/%s/extractions" % (self.base_url, doc.report_id)
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.token,
            "Idempotency-Key": key,
        }
        payload = build_payload(doc)
        status, body = self.post(url, headers, json.dumps(payload, ensure_ascii=False), self.timeout)
        self.write_count += 1
        if status == 409:
            return {"accepted": True, "noop": True, "extraction_id": _parse_id(body)}
        if 200 <= status < 300:
            return {"accepted": True, "noop": False, "extraction_id": _parse_id(body)}
        return {"accepted": False, "status": status, "error": body[:200]}


def _parse_id(body: str) -> str:
    try:
        return str(json.loads(body).get("extraction_id", ""))
    except (ValueError, AttributeError):
        return ""
