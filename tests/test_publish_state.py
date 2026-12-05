"""任务 12：状态机合法/非法转换。"""
import pytest
from report_lookup.publish.state import transition, can_transition, IllegalTransition

def test_legal_path():
    s="extracted"
    for nxt in ("needs_review","confirmed","written_back"):
        s=transition(s,nxt)
    assert s=="written_back"

def test_illegal_extracted_to_written_back():
    with pytest.raises(IllegalTransition) as e:
        transition("extracted","written_back")
    assert e.value.error_code=="ILLEGAL_TRANSITION"

def test_rejected_is_terminal():
    assert not can_transition("rejected","confirmed")
    assert not can_transition("unavailable","written_back")
