"""配置面：端点 / 凭据 / 模型 / 超时 / 并发全走环境变量，零硬编码密钥。

沿用参考实现 `config.py get_env_value` 的环境变量习惯。凭据缺失时的处理分两类：

-  run / submit 等**真实业务路径**：缺凭据显式非零退出（raise MissingCredential），
   不降级到本地样例跑出假成功（任务 9 / 47）。
-  纯本地、离线可跑的场景（目录投递 + 脱敏样本 + 协议替身）：不需要区域平台凭据，
   由 CLI 决定是否调用 require_* —— 配置层只提供校验能力，不强加时机。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, List, Optional


class MissingCredential(Exception):
    """缺少必需凭据。message 指明缺哪一项，供 CLI 打印并退出码非 0。"""

    def __init__(self, names: List[str]) -> None:
        self.names = list(names)
        super().__init__("缺少必需环境变量：%s" % ", ".join(names))


# 全部凭据位（spec.md 固定七项）
CREDENTIAL_KEYS = (
    "region_platform_base_url",
    "region_platform_token",
    "region_db_dsn",
    "model_base_url",
    "model_api_key",
    "model_name",
    "model_timeout",
)


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """读环境变量；空字符串按未设置处理。"""
    value = os.environ.get(key)
    if value is None or value == "":
        return default
    return value


def missing(keys) -> List[str]:
    """返回缺失的环境变量名列表（保持传入顺序）。"""
    return [key for key in keys if not get_env(key)]


def require(keys) -> None:
    """缺任一凭据即抛 MissingCredential（列出全部缺项）。"""
    absent = missing(keys)
    if absent:
        raise MissingCredential(absent)


@dataclass
class Settings:
    """从环境变量装出的运行配置（快照；测试可注入而不改 os.environ）。"""

    region_platform_base_url: str = ""
    region_platform_token: str = ""
    region_db_dsn: str = ""
    model_base_url: str = ""
    model_api_key: str = ""
    model_name: str = ""
    model_timeout: float = 30.0
    workers: int = 1
    max_retries: int = 3
    breaker_threshold: int = 3

    @classmethod
    def from_env(cls) -> "Settings":
        timeout = get_env("model_timeout", "30")
        try:
            timeout_value = float(timeout or 30)
        except (TypeError, ValueError):
            timeout_value = 30.0
        return cls(
            region_platform_base_url=get_env("region_platform_base_url", "") or "",
            region_platform_token=get_env("region_platform_token", "") or "",
            region_db_dsn=get_env("region_db_dsn", "") or "",
            model_base_url=get_env("model_base_url", "") or "",
            model_api_key=get_env("model_api_key", "") or "",
            model_name=get_env("model_name", "") or "",
            model_timeout=timeout_value,
        )

    def require_model(self) -> None:
        require(("model_base_url", "model_api_key", "model_name"))

    def require_platform(self) -> None:
        require(("region_platform_base_url", "region_platform_token"))

    def require_db(self) -> None:
        require(("region_db_dsn",))

    def redacted(self) -> Dict[str, object]:
        """给日志 / --json 用的脱敏配置视图：凭据只显示是否设置。"""
        return {
            "region_platform_base_url": bool(self.region_platform_base_url),
            "region_platform_token": bool(self.region_platform_token),
            "region_db_dsn": bool(self.region_db_dsn),
            "model_base_url": bool(self.model_base_url),
            "model_api_key": bool(self.model_api_key),
            "model_name": self.model_name,
            "model_timeout": self.model_timeout,
        }


# ---- 任务 47：since 水位推进（.state/watermark.json）----

import json as _json
from pathlib import Path as _Path


def load_watermark(state_dir) -> str:
    """读上次成功水位（ISO8601）；不存在返回空串。"""
    path = _Path(state_dir) / "watermark.json"
    if not path.exists():
        return ""
    try:
        data = _json.loads(path.read_text(encoding="utf-8"))
        return str(data.get("since", ""))
    except (ValueError, OSError):
        return ""


def save_watermark(state_dir, since: str) -> None:
    """成功跑批后推进水位（只在成功后调用，失败不推进）。"""
    path = _Path(state_dir) / "watermark.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        _json.dumps({"since": since}, ensure_ascii=False),
        encoding="utf-8",
    )
