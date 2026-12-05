"""共享目录投递形态的读取（任务 10 扩为完整 adapter，含 manifest.csv）。

共享目录的三条现实约束先落在这里：

- 文件名可能不是 UTF-8（Windows 共享盘常见 GB18030 生僻字）→ 逐级解码，
  解不开就用转义展示，不抛栈、不丢文件；
- 文件内容可能不是 UTF-8 → UTF-8 / GB18030 依次尝试，都不行才转义；
- 没有 manifest.csv 时**不猜 report_id** → 只出文件级结果并标 `unlinked`，
  等平台侧补齐关联后再回写。
"""

from __future__ import annotations

import csv
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from ..models import ReportDocument

SUPPORTED_SUFFIXES = (".txt", ".csv", ".pdf")
_ENCODINGS = ("utf-8", "gb18030")


def decode_bytes(raw: bytes) -> str:
    """按 UTF-8 → GB18030 顺序解码；都失败则转义展示（不丢内容、不抛栈）。"""
    for encoding in _ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="backslashreplace")


def decode_filename(name: str) -> str:
    """文件名解码：目录项名可能是 surrogateescape 的原始字节。"""
    return decode_bytes(os.fsencode(name))


def read_text(path: Path) -> str:
    return decode_bytes(path.read_bytes())


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class ScannedFile:
    """目录里的一份待处理文件。"""

    path: Path
    display_name: str
    suffix: str
    source_sha256: str
    size: int


def scan_directory(root: Path) -> List[ScannedFile]:
    """收集目录下受支持的文件（按展示名排序，保证两次跑批顺序一致）。"""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError("输入目录不存在：%s" % root)
    if not root.is_dir():
        raise NotADirectoryError("输入路径不是目录：%s" % root)

    found: List[ScannedFile] = []
    for entry in sorted(os.scandir(root), key=lambda item: decode_filename(item.name)):
        if not entry.is_file():
            continue
        suffix = Path(entry.name).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            continue
        path = Path(entry.path)
        found.append(
            ScannedFile(
                path=path,
                display_name=decode_filename(entry.name),
                suffix=suffix,
                source_sha256=sha256_of(path),
                size=entry.stat().st_size,
            )
        )
    return found


def build_document(scanned: ScannedFile) -> ReportDocument:
    """把目录文件包成内部结构（无 manifest → link_status=unlinked）。"""
    return ReportDocument(
        report_id="unlinked:%s" % scanned.source_sha256[:12],
        file_name=scanned.display_name,
        file_path=str(scanned.path),
        report_kind=scanned.suffix.lstrip("."),
        source_sha256=scanned.source_sha256,
        link_status="unlinked",
    )


# ---- 任务 10 / 44：manifest.csv 关联 + 失败路径 ----

MANIFEST_COLUMNS = ("report_id", "org_id", "org_name", "file_name", "report_kind", "uploaded_at", "sha256")


class ManifestError(Exception):
    """manifest 缺列 / 多表头 / 脏行。"""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__("%s: %s" % (code, detail))


def load_manifest(root: Path) -> Dict[str, Dict[str, str]]:
    """读同目录 manifest.csv，返回 file_name → 行。

    缺列 → ManifestError(MANIFEST_MISSING_COLUMNS) 并列出缺失列名；
    多表头探测 → 只认第一行表头，其余"表头行"当脏行隔离；
    空值脏行 → 跳过不污染其余行。
    """
    manifest_path = root / "manifest.csv"
    if not manifest_path.exists():
        return {}
    text = read_text(manifest_path)
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return {}
    import io

    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    fieldnames = reader.fieldnames or []
    missing = [col for col in MANIFEST_COLUMNS if col not in fieldnames]
    if missing:
        raise ManifestError("MANIFEST_MISSING_COLUMNS", "缺列：" + ",".join(missing))
    result: Dict[str, Dict[str, str]] = {}
    for row in reader:
        file_name = (row.get("file_name") or "").strip()
        if not file_name or file_name in MANIFEST_COLUMNS:  # 空值脏行 / 重复表头行
            continue
        result[file_name] = {col: (row.get(col) or "").strip() for col in MANIFEST_COLUMNS}
    return result


def build_documents_with_manifest(root: Path) -> Tuple[List[ReportDocument], Dict[str, object]]:
    """目录投递主路径：扫描 + manifest 关联。返回 (documents, meta)。

    有 manifest 且命中 → linked（用平台 report_id）；无 manifest / 未命中 → unlinked（不猜）。
    """
    files = scan_directory(root)
    manifest = load_manifest(root)
    documents: List[ReportDocument] = []
    linked = 0
    for scanned in files:
        doc = build_document(scanned)
        row = manifest.get(scanned.display_name)
        if row:
            doc.report_id = row["report_id"]
            doc.org_id = row["org_id"]
            doc.org_name = row["org_name"]
            doc.report_kind = row["report_kind"] or doc.report_kind
            doc.uploaded_at = row["uploaded_at"]
            doc.source_sha256 = row["sha256"] or doc.source_sha256
            doc.link_status = "linked"
            linked += 1
        documents.append(doc)
    meta = {"total": len(documents), "linked": linked, "unlinked": len(documents) - linked}
    return documents, meta


def safe_display_name(name: str) -> str:
    """GBK 生僻字文件名解码失败时保留原始字节的转义展示，不抛栈（任务 44）。"""
    try:
        return decode_filename(name)
    except Exception:
        return os.fsencode(name).decode("utf-8", errors="backslashreplace")
