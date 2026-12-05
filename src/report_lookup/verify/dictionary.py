"""字典映射层（任务 18，判定内核第二层）。

依据：`domain/dictionaries/医保编码规则_ICD与药品.md` §应用要点（医保发〔2019〕55号）：
编码须存在于官方字典库；字典表外置可更新，不硬编码。

本地字典快照做集合查找（O(1)），快照头记录版本号 + 条目数 + sha256；
未匹配分三档：不在字典 / 待人工确认 / 已废弃，各给稳定错误码。
增量同步入口只更新快照，不改判定逻辑；同步失败沿用旧快照并写告警。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

BASIS = "医保发〔2019〕55号 §应用要点（医保编码规则_ICD与药品.md）"

STATUS_ACTIVE = "active"
STATUS_DEPRECATED = "deprecated"
STATUS_PENDING = "pending"


@dataclass
class DictionaryEntry:
    code: str
    name: str
    status: str = STATUS_ACTIVE
    effective_from: str = ""


@dataclass
class Snapshot:
    version: str
    entries: Dict[str, DictionaryEntry] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.entries)

    @property
    def sha256(self) -> str:
        payload = json.dumps(
            {code: {"name": e.name, "status": e.status, "effective_from": e.effective_from}
             for code, e in sorted(self.entries.items())},
            ensure_ascii=False, sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def header(self) -> Dict[str, object]:
        return {"version": self.version, "count": self.count, "sha256": self.sha256}


@dataclass
class DictVerdict:
    code: str
    hit: str            # in_dict / pending / deprecated / not_in_dict
    name: str
    error_code: str
    basis: str = BASIS


DEFAULT_ENTRIES = (
    DictionaryEntry("A01001", "霍乱", STATUS_ACTIVE, "2019-01-01"),
    DictionaryEntry("B02011", "结核", STATUS_ACTIVE, "2019-01-01"),
    DictionaryEntry("C03021", "恶性肿瘤", STATUS_ACTIVE, "2019-01-01"),
    DictionaryEntry("D04031", "贫血", STATUS_DEPRECATED, "2019-01-01"),
    DictionaryEntry("E05041", "甲状腺功能异常", STATUS_PENDING, "2019-01-01"),
)


class DictionaryStore:
    """本地字典快照 + 增量同步入口。"""

    def __init__(self, snapshot: Optional[Snapshot] = None) -> None:
        self.snapshot = snapshot or Snapshot(
            version="v2019.1", entries={e.code: e for e in DEFAULT_ENTRIES}
        )
        self.warnings: List[str] = []

    def lookup(self, code: str) -> DictVerdict:
        """集合查找：命中 → in_dict；废弃 → deprecated；待确认 → pending；其余 not_in_dict。"""
        entry = self.snapshot.entries.get((code or "").strip().upper())
        if entry is None:
            return DictVerdict(code, "not_in_dict", "", "DICT_NOT_FOUND", BASIS)
        if entry.status == STATUS_DEPRECATED:
            return DictVerdict(code, "deprecated", entry.name, "DICT_DEPRECATED", BASIS)
        if entry.status == STATUS_PENDING:
            return DictVerdict(code, "pending", entry.name, "DICT_PENDING", BASIS)
        return DictVerdict(code, "in_dict", entry.name, "OK", BASIS)

    def sync(self, updates: Iterable[DictionaryEntry]) -> bool:
        """增量同步：只更新快照条目；失败（抛异常）沿用旧快照并写告警，返回是否成功。"""
        try:
            additions = list(updates)
            for entry in additions:
                self.snapshot.entries[entry.code] = entry
            # 版本号 bump：按条目数递增，模拟上游发布版本
            self.snapshot.version = "v2019.1+%d" % self.snapshot.count
            return True
        except Exception as exc:  # 同步失败不破坏旧快照
            self.warnings.append("字典同步失败，沿用旧快照：%s" % exc)
            return False

    def save(self, path: Path) -> None:
        """快照落盘（含头部版本 / 条目数 / sha256）。"""
        payload = {
            "header": self.snapshot.header(),
            "entries": [
                {"code": e.code, "name": e.name, "status": e.status, "effective_from": e.effective_from}
                for e in self.snapshot.entries.values()
            ],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "DictionaryStore":
        """从快照加载，校验头部 sha256 一致。"""
        payload = json.loads(path.read_text(encoding="utf-8"))
        entries = {e["code"]: DictionaryEntry(**e) for e in payload["entries"]}
        snapshot = Snapshot(version=payload["header"]["version"], entries=entries)
        store = cls(snapshot)
        if store.snapshot.sha256 != payload["header"]["sha256"]:
            store.warnings.append("快照 sha256 不一致，疑似被改写")
        return store
