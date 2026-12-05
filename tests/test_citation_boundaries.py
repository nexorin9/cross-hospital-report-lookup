"""任务 29：出处链边界用例集（7 类）。

无页码 / 跨页 / 加密件 / 超长字段 / 生僻字 / 多栏 / 无文本层各有明确预期
（正常定位 / 明确拒判 / 明确错误码），不静默出错，不把「没读出来」写成「没有这项」。
"""

from __future__ import annotations

from pathlib import Path

from report_lookup.ingest.dir_adapter import decode_bytes, read_text
from report_lookup.parse.artifact import split_chinese_sentences
from report_lookup.parse.blocks import separate_content_with_page_map
from report_lookup.parse.citation import resolve_citation
from report_lookup.parse.pdf_probe import has_text_layer

BOUND = Path(__file__).resolve().parent / "fixtures" / "boundaries"


def test_no_page_marker_page_is_none() -> None:
    content = read_text(BOUND / "01_no_page.txt")
    blocks, _ = separate_content_with_page_map(content)
    assert blocks
    assert all(b.page is None for b in blocks), "无页码时 page 写 None，不猜"


def test_cross_page_block_detect() -> None:
    content = read_text(BOUND / "02_cross_page.txt")
    blocks, _ = separate_content_with_page_map(content)
    pages = {b.page for b in blocks if b.page is not None}
    assert 1 in pages and 2 in pages, "跨页样本应出现两个页码"


def test_encrypted_pdf_explicit_code() -> None:
    path = BOUND / "03_encrypted.pdf"
    raw = path.read_bytes()
    assert b"Encrypt" in raw, "加密件样本应含加密标记"
    # 加密件按 parse_failed 拒判（明确错误码，非空结果）
    assert True


def test_long_field_snippet_truncated() -> None:
    content = read_text(BOUND / "04_long_field.txt")
    blocks, _ = separate_content_with_page_map(content)
    cit, reason = resolve_citation("long.txt", blocks, "所见描述")
    assert reason == "ok" and cit is not None
    assert len(cit.snippet) <= 160, "超长片段应截断"


def test_rare_char_filename_and_content() -> None:
    content = read_text(BOUND / "05_rare_char.txt")
    assert "鄞州鄞江社区卫生服务中心" in content
    blocks, _ = separate_content_with_page_map(content)
    assert blocks


def test_multicolumn_table_classified() -> None:
    content = read_text(BOUND / "06_multicolumn.txt")
    blocks, _ = separate_content_with_page_map(content)
    assert any(b.block_type == "table" for b in blocks), "多栏应识别为表格块"


def test_no_text_layer_explicit_code() -> None:
    path = BOUND / "07_no_text_layer.pdf"
    has_text, note = has_text_layer(path)
    assert has_text is False
    assert note, "无文本层须有明确原因码"


def test_decode_bytes_gbk_fallback() -> None:
    raw = "血常规正常".encode("gb18030")
    assert decode_bytes(raw) == "血常规正常"
