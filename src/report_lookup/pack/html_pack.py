"""导出包 · 静态 HTML 主屏骨架（批次头 + 四态分布条 + 字段表 + 拒判清单）。

本任务只搭**视觉容器与状态**，不接业务逻辑：

- 字段表与拒判清单用**静态样例数据**占位（任务 13 接真实批次与导出产物）；
- 批次头的「待处理文件数」来自 ``--fixture`` 目录的**实际文件计数**（只数文件，
  不解析内容），保证页面上看到的数字不是凭空写的。

导出包是**自包含单文件 HTML**：令牌（assets/tokens.css）+ 组件层（assets/pack.css）
与图标（内联 SVG）全部内嵌，不连 CDN、不连本地文件 —— 拷给医生双击就能打开。
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence

from .theme import icon, load_styles

# 表格分页：超过 200 行分页，每页 100 行（与 docs/DESIGN.md 表格规范一致）
PAGE_SIZE = 100
PAGE_THRESHOLD = 200

# 四态 → 徽标语义（颜色 + 文字 + 图标三重表达，不靠颜色单独承载含义）
STATE_META = {
    "success": ("成功", "circle-check", "success"),
    "skipped": ("跳过", "hourglass", "warning"),
    "failed": ("失败", "circle-x", "danger"),
    "rejected": ("拒判", "circle-help", "info"),
}

# 字段状态 → 徽标语义
FIELD_STATUS_META = {
    "extracted": ("已抽出", "circle-check", "success"),
    "needs_review": ("待确认", "hourglass", "warning"),
    "conflict": ("冲突", "triangle-alert", "danger"),
    "rejected": ("拒判", "circle-help", "info"),
}


@dataclass
class PackRow:
    """字段表一行：外院报告上已经写着的项目与结论 + 出处锚点。"""

    report_id: str
    name: str
    value: str
    unit: str = ""
    ref_range: str = ""
    file: str = ""
    page: int = 0
    block_id: str = ""
    snippet: str = ""
    status: str = "extracted"


@dataclass
class PackRejected:
    """拒判清单一条：宁可不出值，也给不出处说不清的值。"""

    report_id: str
    name: str
    error_code: str
    reason: str
    action: str
    file: str = ""
    page: int = 0


@dataclass
class PackBatch:
    """一批的导出包视图模型（骨架阶段用样例数据填充）。"""

    org_name: str = ""
    batch_date: str = ""
    file_count: int = 0
    duration: str = ""
    source_dir: str = ""
    states: Dict[str, int] = field(default_factory=dict)
    rows: List[PackRow] = field(default_factory=list)
    rejected: List[PackRejected] = field(default_factory=list)


# ---------------------------------------------------------------- 静态样例数据

SAMPLE_ROWS: List[PackRow] = [
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="空腹血糖",
        value="9.85",
        unit="mmol/L",
        ref_range="3.90-6.10",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="空腹血糖   mmol/L  9.85       ↑          3.90-6.10",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="糖化血红蛋白",
        value="8.2",
        unit="%",
        ref_range="4.0-6.0",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="糖化血红蛋白 %       8.2                   4.0-6.0",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="血红蛋白",
        value="103",
        unit="g/L",
        ref_range="115-150",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="血红蛋白   g/L     103        ↓          115-150",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="血小板计数",
        value="213",
        unit="10^9/L",
        ref_range="125-350",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="血小板计数 10^9/L  213                  125-350",
        status="extracted",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="总胆固醇",
        value="6.31",
        unit="mmol/L",
        ref_range="2.90-5.20",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0003",
        snippet="总胆固醇   mmol/L  6.31       ↑          2.90-5.20",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="低密度脂蛋白胆固醇",
        value="3.88",
        unit="mmol/L",
        ref_range="0.00-3.37",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0003",
        snippet="低密度脂蛋白胆固醇 mmol/L 3.88        ↑          0.00-3.37",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="肌酐",
        value="68",
        unit="umol/L",
        ref_range="41-81",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="肌酐       umol/L  68                    41-81",
        status="extracted",
    ),
    PackRow(
        report_id="unlinked:7b09795e88c8",
        name="白细胞计数",
        value="12.40",
        unit="10^9/L",
        ref_range="3.5-9.5",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
        block_id="b0002",
        snippet="白细胞计数 10^9/L 12.40      ↑          3.5-9.5",
        status="needs_review",
    ),
    PackRow(
        report_id="unlinked:f4c97c664396",
        name="外院结论（超声）",
        value="脂肪肝（轻度）；肝内低回声结节，性质待定。",
        file="鄞州鄞江社区卫生服务中心检验报告.txt",
        page=1,
        block_id="b0001",
        snippet="印象：脂肪肝（轻度）；肝内低回声结节，性质待定。",
        status="extracted",
    ),
    PackRow(
        report_id="unlinked:f4c97c664396",
        name="外院所见（超声）",
        value="肝脏表面光整，实质回声增粗，肝内可见数个低回声结节，最大者约 0.8cm；胆囊壁毛糙，腔内未见结石。",
        file="鄞州鄞江社区卫生服务中心检验报告.txt",
        page=1,
        block_id="b0001",
        snippet="所见：肝脏表面光整，实质回声增粗，肝内可见数个低回声结节，最大者约 0.8cm",
        status="extracted",
    ),
]

SAMPLE_REJECTED: List[PackRejected] = [
    PackRejected(
        report_id="unlinked:03cac5d7f89d",
        name="文档",
        error_code="no_text_layer",
        reason="PDF 无文本层（仅图像，需 OCR 或人工补录）",
        action="请对方机构补投带文本层的 PDF，或改为 Excel 导出",
        file="外院影像报告_扫描件.pdf",
        page=1,
    ),
    PackRejected(
        report_id="unlinked:7b09795e88c8",
        name="外院结论",
        error_code="ambiguous",
        reason="同一段落出现多处，出处不唯一",
        action="人工点开第 2 页确认哪一处是最终结论",
        file="外院检验报告_社区中心_文本层.txt",
        page=2,
    ),
    PackRejected(
        report_id="unlinked:5b1de0c9a7f2",
        name="检验项目表",
        error_code="parse_failed",
        reason="表头层级无法识别（缺列：检测结果）",
        action="核对导出模板列名，或改用 PDF 投递",
        file="外院检验报告_Excel导出.csv",
        page=1,
    ),
]

SAMPLE_STATES = {"success": 8, "skipped": 1, "failed": 0, "rejected": 3}


def sample_batch(file_count: int = 0, source_dir: str = "") -> PackBatch:
    """骨架样例批次：字段与拒判用静态样例，文件数与来源目录来自真实目录。"""
    return PackBatch(
        org_name="鄞州鄞江社区卫生服务中心（外院）",
        batch_date="2026-09-15",
        file_count=file_count,
        duration="18.4 秒",
        source_dir=source_dir,
        states=dict(SAMPLE_STATES),
        rows=list(SAMPLE_ROWS),
        rejected=list(SAMPLE_REJECTED),
    )


# --------------------------------------------------------------------- 工具

def esc(text: object) -> str:
    """HTML 转义（样例数据含文件名与原文片段，必须转义）。"""
    return html.escape(str(text), quote=True)


def paginate(
    rows: Sequence[PackRow],
    page_size: int = PAGE_SIZE,
    threshold: int = PAGE_THRESHOLD,
) -> List[List[PackRow]]:
    """超过 200 行才分页（每页 100 行）；未超阈值时一次性给完。"""
    if len(rows) <= threshold:
        return [list(rows)]
    pages: List[List[PackRow]] = []
    for start in range(0, len(rows), page_size):
        pages.append(list(rows[start:start + page_size]))
    return pages


def _badge(text: str, icon_name: str, tone: str) -> str:
    return (
        '<span class="badge badge--%s">%s<span>%s</span></span>'
        % (tone, icon(icon_name, "icon"), esc(text))
    )


# ------------------------------------------------------------------ 各区块

def _document(batch: PackBatch) -> str:
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>外院检查报告调阅包</title>\n"
        "<style>\n%s\n</style>\n" % load_styles()
    )


def _notice(batch: PackBatch) -> str:
    return (
        '<div class="notice">%s<div><strong>视觉骨架预览</strong>：'
        "字段表与拒判清单为静态样例数据，尚未接入真实取数与判定"
        "（接真实批次的实现在后续任务）；批次头的文件数取自样例目录 "
        "<code>%s</code>。</div></div>"
        % (icon("triangle-alert"), esc(batch.source_dir or "（未指定）"))
    )


def _batch_head(batch: PackBatch) -> str:
    meta = [
        ("外院机构", batch.org_name),
        ("批次日期", batch.batch_date),
        ("待处理文件", "%d 份" % batch.file_count),
        ("本批耗时", batch.duration),
    ]
    meta_html = "".join(
        '<div><dt>%s</dt><dd>%s</dd></div>' % (esc(label), esc(value))
        for label, value in meta
    )
    return (
        '<header class="batch-head">'
        '<div class="batch-head__title">'
        "<h1>外院检查报告调阅包</h1>"
        '<p class="batch-head__desc">外院已做的检查与结论，逐条标出「哪个文件 · 第几页 · 第几块」，'
        "确认后幂等回写区域平台。</p>"
        "</div>"
        '<dl class="batch-meta">%s</dl>'
        "</header>" % meta_html
    )


def _distribution(batch: PackBatch) -> str:
    states = batch.states or {}
    segments = []
    legend = []
    for key in ("success", "skipped", "failed", "rejected"):
        label, icon_name, tone = STATE_META[key]
        count = int(states.get(key, 0))
        if count > 0:
            segments.append(
                '<span class="dist__seg dist__seg--%s" style="flex-grow: %d"></span>'
                % (tone, count)
            )
        legend.append(
            '<li>%s<span class="dist__label">%s</span>'
            '<span class="dist__count tnum">%d</span></li>'
            % (icon(icon_name, "icon icon--%s" % tone), esc(label), count)
        )
    total = sum(int(value) for value in states.values())
    bar = "".join(segments) if segments else '<span class="dist__seg"></span>'
    return (
        '<section class="dist" aria-labelledby="dist-title">'
        '<div class="dist__head"><h2 id="dist-title">四态分布</h2>'
        '<span class="dist__hint">共 %d 份文件：管理员先看「有没有要人补录的」</span></div>'
        '<div class="dist__bar" role="img" aria-label="四态分布：成功 %d、跳过 %d、失败 %d、拒判 %d">%s</div>'
        '<ul class="dist__legend">%s</ul>'
        "</section>"
        % (
            total,
            int(states.get("success", 0)),
            int(states.get("skipped", 0)),
            int(states.get("failed", 0)),
            int(states.get("rejected", 0)),
            bar,
            "".join(legend),
        )
    )


def _field_row(row: PackRow) -> str:
    label, icon_name, tone = FIELD_STATUS_META.get(
        row.status, ("待确认", "hourglass", "warning")
    )
    anchor = "第 %d 页 · %s" % (row.page, row.block_id)
    cite = "%s · %s" % (row.file, anchor)
    sub = ""
    if row.unit or row.ref_range:
        sub = '<div class="cell-sub">%s %s</div>' % (
            esc(row.unit),
            esc(row.ref_range),
        )
    return (
        "<tr tabindex=\"0\">"
        '<td data-label="项目">%s</td>'
        '<td data-label="结果">%s%s</td>'
        '<td data-label="单位" class="col-unit">%s</td>'
        '<td data-label="参考区间" class="col-range col-num">%s</td>'
        '<td data-label="出处" class="col-cite" title="%s">'
        '<span class="cite-anchor">%s</span>'
        '<span class="cite-file">%s</span></td>'
        '<td data-label="原文片段" class="col-snippet" title="%s">%s</td>'
        '<td data-label="状态">%s</td>'
        "</tr>"
        % (
            esc(row.name),
            esc(row.value),
            sub,
            esc(row.unit),
            esc(row.ref_range),
            esc(cite),
            esc(anchor),
            esc(row.file),
            esc(row.snippet),
            esc(row.snippet),
            _badge(label, icon_name, tone),
        )
    )


def _fields_panel(batch: PackBatch) -> str:
    pages = paginate(batch.rows)
    page_rows = pages[0] if pages else []
    body = "".join(_field_row(row) for row in page_rows) or (
        '<tr><td colspan="7">%s</td></tr>' % _empty_state()
    )
    pager = _pager(len(batch.rows), len(pages))
    return (
        '<section class="panel" aria-labelledby="fields-title">'
        '<div class="panel__head"><h2 id="fields-title">字段表</h2>'
        '<div class="toolbar">'
        '<div class="field"><label for="filter-name">按项目名筛选</label>'
        '<input id="filter-name" class="input" type="search" placeholder="如：空腹血糖" disabled></div>'
        "</div></div>"
        '<div class="table-wrap"><table class="data-table">'
        "<colgroup>"
        '<col style="width: 13%%"><col style="width: 21%%"><col style="width: 7%%">'
        '<col style="width: 10%%"><col style="width: 20%%"><col style="width: 19%%">'
        '<col style="width: 10%%">'
        "</colgroup>"
        "<thead><tr>"
        "<th scope=\"col\">项目</th><th scope=\"col\">结果</th><th scope=\"col\" class=\"col-unit\">单位</th>"
        "<th scope=\"col\" class=\"col-range col-num\">参考区间</th><th scope=\"col\">出处</th>"
        "<th scope=\"col\">原文片段</th><th scope=\"col\">状态</th>"
        "</tr></thead>"
        "<tbody>%s</tbody></table></div>"
        "%s"
        "</section>" % (body, pager)
    )


def _empty_state() -> str:
    return (
        '<div class="state">%s<div class="state__title">共享目录本批没有可调阅的字段</div>'
        '<div>请先确认区域平台已把当日外院报告投递到共享目录，或改用正式接口取数</div>'
        '<div class="state__action">下一步：检查投递目录与文件后缀，或用 --from-api 走接口取数</div></div>'
        % icon("inbox")
    )


def _pager(total: int, page_count: int) -> str:
    buttons = []
    buttons.append(
        '<button class="pager__btn" type="button" disabled>上一页</button>'
    )
    for index in range(1, page_count + 1):
        current = ' aria-current="page"' if index == 1 else ""
        buttons.append(
            '<button class="pager__btn" type="button"%s>%d</button>' % (current, index)
        )
    buttons.append('<button class="pager__btn" type="button" disabled>下一页</button>')
    return (
        '<div class="pager"><span>共 %d 行 · 第 1 / %d 页（每页 %d 行，超过 %d 行分页）</span>'
        '<span class="pager__pages">%s</span></div>'
        % (total, page_count, PAGE_SIZE, PAGE_THRESHOLD, "".join(buttons))
    )


def _rejected_panel(batch: PackBatch) -> str:
    items = []
    for entry in batch.rejected:
        cite = "%s · 第 %d 页" % (entry.file, entry.page)
        items.append(
            "<li>"
            '<div class="reject-item__head">'
            "%s<span class=\"panel__hint\">%s</span></div>"
            '<div class="error-state">%s<div><div>%s</div>'
            '<div class="error-code">%s</div>'
            '<div class="error-hint">处理建议：%s</div></div></div>'
            "</li>"
            % (
                _badge(entry.name, "circle-help", "info"),
                esc(cite),
                icon("triangle-alert"),
                esc(entry.reason),
                esc(entry.error_code),
                esc(entry.action),
            )
        )
    body = (
        '<ul class="reject-list">%s</ul>' % "".join(items)
    ) if items else _empty_state()
    return (
        '<section class="panel" aria-labelledby="rejected-title">'
        '<div class="panel__head"><h2 id="rejected-title">拒判清单</h2>'
        '<span class="panel__hint">读不出或说不清出处的字段一律进这里，不进平台「已确认」区</span></div>'
        "%s</section>" % body
    )


def _states_panel() -> str:
    buttons = (
        '<div class="states__row">'
        '<button class="btn btn--primary" type="button">%s<span>确认并回写区域平台</span></button>'
        '<button class="btn btn--secondary" type="button">%s<span>导出 CSV</span></button>'
        '<button class="btn btn--secondary demo-focus" type="button">%s<span>键盘焦点态</span></button>'
        '<button class="btn btn--secondary is-disabled" type="button" disabled>%s<span>已禁用</span></button>'
        '<button class="btn btn--primary is-loading" type="button">%s<span>回写中…</span></button>'
        "</div>"
        % (
            icon("square-check"),
            icon("download"),
            icon("search"),
            icon("square"),
            icon("loader"),
        )
    )
    rows = (
        '<div class="table-wrap"><table class="data-table">'
        "<thead><tr><th scope=\"col\">行状态</th><th scope=\"col\">表现</th></tr></thead>"
        "<tbody>"
        '<tr><td data-label="行状态">默认</td><td data-label="表现">白底，36px 行高</td></tr>'
        '<tr><td data-label="行状态">悬停</td><td data-label="表现">浅灰底，120ms 过渡</td></tr>'
        '<tr class="is-selected" tabindex="0"><td data-label="行状态">选中</td>'
        '<td data-label="表现">浅青底 + 左侧 3px 主色标尺</td></tr>'
        '<tr class="is-disabled" tabindex="0"><td data-label="行状态">禁用</td>'
        '<td data-label="表现">灰底 + 占位文字</td></tr>'
        "<tr><td data-label=\"行状态\">加载</td>"
        '<td data-label="表现"><span class="skeleton"></span></td></tr>'
        "</tbody></table></div>"
    )
    return (
        '<section class="states" aria-labelledby="states-title">'
        "<h2 id=\"states-title\">组件状态（七态齐备）</h2>"
        '<p class="states__desc">每个可交互元素都要有：默认 / 悬停 / 按下 / 焦点可见 / 禁用 / 加载 / 空与错。'
        "少一态视为未完成。</p>"
        '<div class="states__group"><h3>按钮：默认 / 悬停 / 按下 / 焦点可见 / 禁用 / 加载</h3>%s</div>'
        '<div class="states__group"><h3>表格行：默认 / 悬停 / 选中 / 禁用 / 加载</h3>%s</div>'
        '<div class="states__group"><h3>空态与错态</h3>'
        '<div class="states__row"><div class="state-card">'
        '<div class="state-card__name">空态</div>%s</div>'
        '<div class="state-card">'
        '<div class="state-card__name">错态</div>'
        '<div class="error-state">%s<div><div>解析后端不可达</div>'
        '<div class="error-code">backend_unavailable</div>'
        '<div class="error-hint">处理建议：检查解析后端配置后重跑，历史已解析结果不受影响</div>'
        "</div></div></div></div></div></div>"
        "</section>"
        % (
            buttons,
            rows,
            _empty_state(),
            icon("triangle-alert"),
        )
    )


def _footer(batch: PackBatch) -> str:
    return (
        '<footer class="pack-foot">外院检查报告调阅 · 导出包自包含静态页'
        "（样式与图标全部内嵌，可离线打开与打印）</footer>"
        "</div></body></html>"
    )


def render_pack(batch: PackBatch) -> str:
    """渲染完整的自包含静态 HTML。"""
    return "\n".join(
        [
            _document(batch),
            '<div class="page">',
            '<a class="skip-link" href="#main">跳到主内容</a>',
            '<main id="main">',
            _notice(batch),
            _batch_head(batch),
            _distribution(batch),
            _fields_panel(batch),
            _rejected_panel(batch),
            _states_panel(),
            "</main>",
            _footer(batch),
        ]
    )


def write_pack(path: Path, batch: PackBatch) -> Path:
    """渲染并落盘，返回产物路径。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_pack(batch), encoding="utf-8")
    return path
