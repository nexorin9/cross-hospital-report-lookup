"""批量编排（竖切最小版；任务 11 补并发与超时，任务 48 补增量跳过）。

对照参考实现：

- `raganything/batch.py:34 BatchMixin.process_folder_complete` —— 按后缀收集文件、
  逐文件 try/except（一份坏文件不拖垮整批）、成功与失败分列；
- `raganything/batch_parser.py:28 BatchProcessingResult` —— 三态 + `success_rate`
  把「跳过」计入完成。

本产品把三态扩为四态：**成功 / 失败 / 跳过 / 拒判**。拒判单列，不计入成功 ——
「读不出」和「读出来但有歧义」是两回事，混在一起就看不出哪些文件要人看一眼。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..extract.conclusion import extract_conclusions, resolve_hit
from ..ingest.dir_adapter import ScannedFile, build_document, read_text
from ..models import Field, Rejected
from ..parse.blocks import separate_content_with_page_map
from ..parse.pdf_probe import has_text_layer

STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"
STATUS_REJECTED = "rejected"


@dataclass
class DocumentResult:
    """单份文件的处理结果。"""

    report_id: str
    file_name: str
    status: str
    field_count: int = 0
    error_code: str = ""
    message: str = ""
    fields: List[Field] = field(default_factory=list)
    rejected: List[Rejected] = field(default_factory=list)


@dataclass
class BatchSummary:
    """整批的四态汇总。"""

    total: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0
    rejected: int = 0
    processing_time: float = 0.0
    errors: Dict[str, str] = field(default_factory=dict)
    documents: List[DocumentResult] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        """成功率：跳过计入完成（与参考实现的 success_rate 口径一致）。"""
        if self.total == 0:
            return 0.0
        return (self.successful + self.skipped) / self.total * 100.0

    def as_dict(self) -> Dict[str, object]:
        return {
            "total": self.total,
            "successful": self.successful,
            "failed": self.failed,
            "skipped": self.skipped,
            "rejected": self.rejected,
            "success_rate": round(self.success_rate, 2),
            "processing_time": round(self.processing_time, 3),
            "errors": self.errors,
            "documents": [
                {
                    "report_id": doc.report_id,
                    "file_name": doc.file_name,
                    "status": doc.status,
                    "field_count": doc.field_count,
                    "error_code": doc.error_code,
                    "message": doc.message,
                }
                for doc in self.documents
            ],
        }


def process_file(scanned: ScannedFile) -> DocumentResult:
    """处理一份文件：解析 → 抽字段 → 挂出处。异常不外抛，由调用方归入失败态。"""
    document = build_document(scanned)
    report_id = document.report_id

    if scanned.suffix == ".pdf":
        has_text, note = has_text_layer(scanned.path)
        if not has_text:
            return DocumentResult(
                report_id=report_id,
                file_name=scanned.display_name,
                status=STATUS_REJECTED,
                error_code="no_text_layer",
                message=note,
                rejected=[
                    Rejected(
                        report_id=report_id,
                        name="文档",
                        reason=note,
                        error_code="no_text_layer",
                    )
                ],
            )
        # 有文本层的 PDF 走正式解析后端（后续任务接入），竖切阶段不猜内容
        return DocumentResult(
            report_id=report_id,
            file_name=scanned.display_name,
            status=STATUS_REJECTED,
            error_code="backend_unavailable",
            message="PDF 文本层解析后端尚未接入，已拒判而非产出空值",
            rejected=[
                Rejected(
                    report_id=report_id,
                    name="文档",
                    reason="PDF 文本层解析后端尚未接入",
                    error_code="backend_unavailable",
                )
            ],
        )

    content = read_text(scanned.path)
    if not content.strip():
        return DocumentResult(
            report_id=report_id,
            file_name=scanned.display_name,
            status=STATUS_REJECTED,
            error_code="no_text_layer",
            message="文件无可提取字符层",
            rejected=[
                Rejected(
                    report_id=report_id,
                    name="文档",
                    reason="文件无可提取字符层",
                    error_code="no_text_layer",
                )
            ],
        )

    blocks, _intervals = separate_content_with_page_map(content)
    hits = extract_conclusions(blocks)

    fields: List[Field] = []
    rejected: List[Rejected] = []
    for hit in hits:
        citation, reason = resolve_hit(scanned.display_name, blocks, hit)
        if reason == "ambiguous":
            # 候选块不唯一 → 不出值，进拒判清单（对齐「歧义不产猜测」口径）
            rejected.append(
                Rejected(
                    report_id=report_id,
                    name=hit.name,
                    reason="同一段落出现多处，出处不唯一",
                    error_code="ambiguous",
                    citation=citation,
                )
            )
            continue
        if not hit.value:
            rejected.append(
                Rejected(
                    report_id=report_id,
                    name=hit.name,
                    reason="结论段取不到值",
                    error_code="parse_failed",
                    citation=citation,
                )
            )
            continue
        fields.append(
            Field(
                report_id=report_id,
                name=hit.name,
                value=hit.value,
                status="extracted",
                citation=citation,
            )
        )

    if not fields:
        return DocumentResult(
            report_id=report_id,
            file_name=scanned.display_name,
            status=STATUS_REJECTED,
            error_code="no_field_extracted",
            message="未从文本层抽到结论段落",
            rejected=rejected,
        )

    return DocumentResult(
        report_id=report_id,
        file_name=scanned.display_name,
        status=STATUS_SUCCESS,
        field_count=len(fields),
        fields=fields,
        rejected=rejected,
    )


def run_batch(files: List[ScannedFile]) -> BatchSummary:
    """跑一批文件，产出四态汇总。"""
    started = time.time()
    summary = BatchSummary(total=len(files))

    for scanned in files:
        try:
            result = process_file(scanned)
        except Exception as exc:  # 单份坏文件不拖垮整批
            result = DocumentResult(
                report_id="unlinked:%s" % scanned.source_sha256[:12],
                file_name=scanned.display_name,
                status=STATUS_FAILED,
                error_code="parse_failed",
                message="%s: %s" % (type(exc).__name__, exc),
            )
        summary.documents.append(result)
        if result.status == STATUS_SUCCESS:
            summary.successful += 1
        elif result.status == STATUS_FAILED:
            summary.failed += 1
            summary.errors[result.file_name] = result.message
        elif result.status == STATUS_SKIPPED:
            summary.skipped += 1
        else:
            summary.rejected += 1
            summary.errors.setdefault(result.file_name, "%s %s" % (result.error_code, result.message))

    summary.processing_time = time.time() - started
    return summary


# ---- 任务 11：并发 + 每文件超时 + 四态汇总增强 ----

import concurrent.futures
from dataclasses import replace
from typing import Callable, Sequence, Tuple


def process_file_safe(scanned: ScannedFile) -> DocumentResult:
    """单文件处理 + 异常隔离（退出给调用方，不抛栈）。"""
    try:
        return process_file(scanned)
    except Exception as exc:
        return DocumentResult(
            report_id="unlinked:%s" % scanned.source_sha256[:12],
            file_name=scanned.display_name,
            status=STATUS_FAILED,
            error_code="PARSE_FAILED",
            message="%s: %s" % (type(exc).__name__, exc),
        )


def run_batch_concurrent(
    files: Sequence[ScannedFile],
    workers: int = 1,
    timeout: float = 30.0,
    processor: Callable[[ScannedFile], DocumentResult] = None,
) -> BatchSummary:
    """并发跑批 + 每文件超时 + 四态汇总。

    单文件异常或超时单独记 failed，其余照常产出（不拖垮整批）。
    成功率口径：跳过计入完成（与源 success_rate 一致），拒判单列不计入成功。
    """
    started = time.time()
    summary = BatchSummary(total=len(files))
    processor = processor or process_file_safe
    workers = max(1, workers)

    results_with_index: List[Tuple[int, DocumentResult]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        future_to_index = {
            pool.submit(processor, scanned): index for index, scanned in enumerate(files)
        }
        for future in concurrent.futures.as_completed(future_to_index):
            index = future_to_index[future]
            try:
                result = future.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                scanned = files[index]
                result = DocumentResult(
                    report_id="unlinked:%s" % scanned.source_sha256[:12],
                    file_name=scanned.display_name,
                    status=STATUS_FAILED,
                    error_code="TIMEOUT",
                    message="单文件处理超时（%.1fs）" % timeout,
                )
            except Exception as exc:
                scanned = files[index]
                result = DocumentResult(
                    report_id="unlinked:%s" % scanned.source_sha256[:12],
                    file_name=scanned.display_name,
                    status=STATUS_FAILED,
                    error_code="PARSE_FAILED",
                    message=str(exc),
                )
            results_with_index.append((index, result))

    # 按输入顺序落汇总（可复现）
    for _index, result in sorted(results_with_index, key=lambda pair: pair[0]):
        summary.documents.append(result)
        if result.status == STATUS_SUCCESS:
            summary.successful += 1
        elif result.status == STATUS_FAILED:
            summary.failed += 1
            summary.errors[result.file_name] = result.message
        elif result.status == STATUS_SKIPPED:
            summary.skipped += 1
        else:
            summary.rejected += 1
            summary.errors.setdefault(result.file_name, "%s %s" % (result.error_code, result.message))
    summary.processing_time = time.time() - started
    return summary
