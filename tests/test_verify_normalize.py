"""任务 19：值域归一四类用例。"""
from report_lookup.verify.normalize import (
    normalize_number, normalize_unit, split_reference, normalize_date, verify_value_in_snippet,
)

def test_unit_alias():
    assert normalize_unit("g/l") == "g/L"
    assert normalize_unit("10^9/l") == "10^9/L"
    assert normalize_unit("umol/l") == "μmol/L"

def test_reference_split():
    low, high, op = split_reference("<3.5-9.5")
    assert low == "3.5" and high == "9.5" and op == "<"

def test_date_formats():
    assert normalize_date("2026-09-14") == ("2026-09-14", False)
    assert normalize_date("2026/9/14") == ("2026-09-14", False)
    d, unparsed = normalize_date("昨天")
    assert unparsed is True and d == "昨天"

def test_value_mismatch_reject():
    ok, _ = verify_value_in_snippet("99.9", "白细胞 12.40", "99.9")
    assert ok is False

def test_thousands_normalized():
    assert normalize_number("1,234.5") == "1234.5"
