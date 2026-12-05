"""正式接口 adapter（任务 10 / 43）：GET 区域平台 shared-reports + 失败路径。

主路径：`GET {region_platform_base_url}/api/v1/shared-reports?since={iso8601}&org_id={org_id}`，
`Authorization: Bearer $region_platform_token`；响应 items[] → ReportDocument。
失败路径：超时 / 非 2xx / 字段缺失 / 分页 next_cursor 异常，各给明确错误码。
用标准库 urllib + 可注入 transport（测试用本地协议替身，非最终对接方式）。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from ..config import Settings
from ..models import ReportDocument

ITEM_REQUIRED = ("report_id", "org_id", "file_name", "report_kind", "uploaded_at", "sha256")


class AdapterError(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__("%s: %s" % (code, detail))


def default_http_get(url: str, headers: Dict[str, str], timeout: float) -> str:
    """默认 HTTP GET（真实出站路径）。"""
    request = urllib.request.Request(url, method="GET", headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


def item_to_document(item: Dict) -> ReportDocument:
    """平台 items[] 条目 → 同构 ReportDocument。"""
    return ReportDocument(
        report_id=str(item["report_id"]),
        org_id=str(item.get("org_id", "")),
        org_name=str(item.get("org_name", "")),
        file_name=str(item.get("file_name", "")),
        file_path=str(item.get("file_url", "")),
        report_kind=str(item.get("report_kind", "")),
        source_sha256=str(item.get("sha256", "")),
        uploaded_at=str(item.get("uploaded_at", "")),
        link_status="linked",
    )


def fetch_api(
    settings: Settings,
    since: str = "",
    org_id: str = "",
    http_get: Optional[Callable[[str, Dict[str, str], float], str]] = None,
) -> Tuple[List[ReportDocument], Dict[str, object]]:
    """拉一页 + 推进分页。返回 (documents, meta)，meta 含 incomplete / next_cursor / 错误。"""
    getter = http_get or default_http_get
    base = settings.region_platform_base_url.rstrip("/")
    params = {"since": since, "org_id": org_id}
    url = base + "/api/v1/shared-reports?" + urllib.parse.urlencode(params)
    headers = {"Authorization": "Bearer " + settings.region_platform_token}

    documents: List[ReportDocument] = []
    meta: Dict[str, object] = {"incomplete": False, "next_cursor": None, "error_code": ""}
    cursor = ""
    while True:
        page_url = url + (("&cursor=" + urllib.parse.quote(cursor)) if cursor else "")
        try:
            raw = getter(page_url, headers, settings.model_timeout)
        except Exception as exc:
            name = type(exc).__name__
            if "timeout" in name.lower() or "timeout" in str(exc).lower():
                meta["error_code"] = "API_TIMEOUT"
            elif "refused" in str(exc).lower() or "connection" in str(exc).lower() or "url" in name.lower():
                meta["error_code"] = "API_CONNECTION"
            else:
                meta["error_code"] = "API_HTTP_ERROR"
            meta["incomplete"] = True
            meta["detail"] = str(exc)[:200]
            break
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError):
            meta["error_code"] = "API_BAD_JSON"
            meta["incomplete"] = True
            break
        items = payload.get("items")
        if not isinstance(items, list):
            meta["error_code"] = "API_MISSING_ITEMS"
            meta["incomplete"] = True
            meta["detail"] = raw[:200]
            break
        for index, item in enumerate(items):
            missing = [key for key in ITEM_REQUIRED if key not in item]
            if missing:
                meta["error_code"] = "API_MISSING_FIELDS"
                meta["incomplete"] = True
                meta["detail"] = "item[%d] 缺 %s，原始片段=%s" % (index, ",".join(missing), str(item)[:160])
                break
            documents.append(item_to_document(item))
        if meta["incomplete"]:
            break
        next_cursor = payload.get("next_cursor")
        if next_cursor in (None, "", "null"):
            meta["next_cursor"] = None
            break
        if not isinstance(next_cursor, str) or next_cursor == cursor:
            meta["error_code"] = "API_BAD_CURSOR"
            meta["incomplete"] = True
            break
        cursor = next_cursor
        meta["next_cursor"] = cursor
    return documents, meta
