"""任务 5：编码结构层四类用例。"""
import pytest
from report_lookup.verify.code_layers import validate_code, guess_kind, chapter_of

def test_valid_icd10():
    v = validate_code("A01001", "icd10")
    assert v.ok and v.kind == "icd10" and v.error_code == "OK"

def test_valid_operation():
    v = validate_code("123456", "operation")
    assert v.ok and v.kind == "operation"

def test_missing_digits():
    v = validate_code("A010", "icd10")
    assert not v.ok and v.error_code == "CODE_LENGTH"

def test_bad_charset():
    v = validate_code("A010@1", "icd10")
    assert not v.ok and v.error_code == "CODE_CHARSET"

def test_chapter_and_basis():
    v = validate_code("A01001", "icd10")
    assert chapter_of("A01001") == "A"
    assert "医保发〔2019〕55号" in v.basis
