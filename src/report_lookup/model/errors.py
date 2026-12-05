"""模型调用错误语义映射（任务 38）。

把各类失败映射为稳定错误码与可读提示，业务层只看错误码不看厂商异常 ——
换端点时行为不变。每个错误码带「是否可重试」标记，交给退避层决定是否重试。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class ErrorSpec:
    code: str
    message: str
    retryable: bool


# 五类错误码表（稳定，可断言），与 spec.md 拒判态独立：这里是模型调用层语义。
ERROR_TABLE: Dict[str, ErrorSpec] = {
    "TIMEOUT": ErrorSpec("TIMEOUT", "模型调用超时", True),
    "CONNECTION_REFUSED": ErrorSpec("CONNECTION_REFUSED", "无法连接模型服务", True),
    "HTTP_ERROR": ErrorSpec("HTTP_ERROR", "模型服务返回非 2xx", False),
    "UNPARSEABLE": ErrorSpec("UNPARSEABLE", "模型响应无法解析为结构化输出", False),
    "SCHEMA_INVALID": ErrorSpec("SCHEMA_INVALID", "模型响应未通过字段 schema 校验", False),
}
# 4xx 客户错误不可重试（HTTP_ERROR 的具体子类由调用方标记）；5xx 可重试。
RETRYABLE_HTTP_STATUS = set(range(500, 600)) | {408, 429}


class ModelCallError(Exception):
    """业务层看到的统一异常：只带稳定错误码，不暴露厂商异常类型。"""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        spec = ERROR_TABLE.get(code, ErrorSpec(code, code, False))
        self.retryable = spec.retryable
        self.message = spec.message
        self.detail = detail
        super().__init__("%s: %s%s" % (code, self.message, (" - " + detail) if detail else ""))


def classify_http_status(status: int) -> str:
    """把 HTTP 状态码映射为错误码；可重试的 5xx/408/429 也归 HTTP_ERROR，
    但 retryable 由 from_http_status 单独决定。"""
    return "HTTP_ERROR"


def from_http_status(status: int, detail: str = "") -> ModelCallError:
    """按状态码构造 HTTP_ERROR；可重试标记由状态码集合决定（任务 38 / 51）。"""
    error = ModelCallError("HTTP_ERROR", detail or "HTTP %d" % status)
    # dataclass frozen，无法改 retryable；用一个轻量子类属性覆盖
    error.retryable = status in RETRYABLE_HTTP_STATUS
    return error


def map_exception(exc: Exception) -> ModelCallError:
    """把底层（含厂商 SDK / urllib / socket）异常统一映射为稳定错误码。

    业务层不 import 厂商 SDK —— 这里按异常类型名与消息关键字判断，不解耦到具体包。
    """
    name = type(exc).__name__
    text = "%s %s" % (name, str(exc))
    low = text.lower()
    if "timeout" in low or "timedout" in low or name in ("TimeoutError", "SocketTimeout"):
        return ModelCallError("TIMEOUT", str(exc))
    if "refused" in low or "connection" in low or "unreachable" in low or name in ("ConnectionRefusedError", "URLError"):
        return ModelCallError("CONNECTION_REFUSED", str(exc))
    return ModelCallError("UNPARSEABLE", str(exc))


def all_codes() -> Dict[str, ErrorSpec]:
    return dict(ERROR_TABLE)
