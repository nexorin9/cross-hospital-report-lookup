"""只读视图 adapter（任务 10 / 45）：只读 SQL 直连 $region_db_dsn。

视图 `V_SHARED_REPORT(report_id, org_id, org_name, file_path, file_name, report_kind, uploaded_at, sha256)`。
失败路径：连不上 / 只读账号无权限 / 编码非 UTF-8 / 字段改名 —— 各给明确错误码；
字段改名时提示实际可用列（与期望列的差集），让信息科一眼看懂是上游改字段还是视图没同步。
只读账号权限不足时明确报权限错误，不做任何写操作。

DBAPI 可注入（测试用假 cursor，非最终对接方式）；默认不 import 任何具体驱动，
由运行时按 DSN scheme 选择（院内可自托管驱动）。
"""

from __future__ import annotations

from typing import Callable, Dict, Iterable, List, Sequence, Tuple

from ..models import ReportDocument

EXPECTED_COLUMNS = ("report_id", "org_id", "org_name", "file_path", "file_name", "report_kind", "uploaded_at", "sha256")


class ViewAdapterError(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__("%s: %s" % (code, detail))


def rows_to_documents(columns: Sequence[str], rows: Iterable[Sequence]) -> List[ReportDocument]:
    """视图结果集 → 同构 ReportDocument。"""
    index = {name: i for i, name in enumerate(columns)}
    documents: List[ReportDocument] = []
    for row in rows:
        def cell(name: str) -> str:
            pos = index.get(name)
            if pos is None or pos >= len(row) or row[pos] is None:
                return ""
            value = row[pos]
            if isinstance(value, bytes):
                # 编码非 UTF-8 → GB18030 兜底；仍失败用转义，不抛栈
                for encoding in ("utf-8", "gb18030"):
                    try:
                        return value.decode(encoding)
                    except UnicodeDecodeError:
                        continue
                return value.decode("utf-8", errors="backslashreplace")
            return str(value)

        documents.append(ReportDocument(
            report_id=cell("report_id"),
            org_id=cell("org_id"),
            org_name=cell("org_name"),
            file_path=cell("file_path"),
            file_name=cell("file_name"),
            report_kind=cell("report_kind"),
            uploaded_at=cell("uploaded_at"),
            source_sha256=cell("sha256"),
            link_status="linked",
        ))
    return documents


def fetch_view(
    dsn: str,
    query: Callable[[str], Tuple[List[str], List[Sequence]]],
) -> Tuple[List[ReportDocument], Dict[str, object]]:
    """执行只读视图查询。query(dsn) -> (columns, rows)，由调用方注入 DBAPI 实现。

    字段改名 → VIEW_COLUMN_MISMATCH 并给实际可用列与期望列的差集；
    权限不足 → VIEW_PERMISSION_DENIED；连不上 → VIEW_CONNECTION_FAILED。
    """
    if not dsn:
        raise ViewAdapterError("VIEW_CONNECTION_FAILED", "DSN 为空")
    try:
        columns, rows = query(dsn)
    except ViewAdapterError:
        raise
    except Exception as exc:
        message = str(exc).lower()
        if "permission" in message or "read-only" in message or "denied" in message or "readonly" in message:
            raise ViewAdapterError("VIEW_PERMISSION_DENIED", str(exc))
        raise ViewAdapterError("VIEW_CONNECTION_FAILED", str(exc))

    columns = [str(c) for c in columns]
    missing = [col for col in EXPECTED_COLUMNS if col not in columns]
    if missing:
        raise ViewAdapterError(
            "VIEW_COLUMN_MISMATCH",
            "缺列 %s；实际可用列：%s" % (",".join(missing), ",".join(columns)),
        )
    documents = rows_to_documents(columns, rows)
    return documents, {"total": len(documents), "columns": columns}
