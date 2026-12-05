"""任务 23：拒判三态 + 失败后状态未误推进。"""
from report_lookup.verify.refuse import (
    trigger, trigger_unavailable, trigger_no_text_layer, trigger_parse_failed, all_states,
)

def test_three_triggers():
    assert trigger_unavailable()["error_code"] == "UNAVAILABLE"
    assert trigger_no_text_layer()["error_code"] == "NO_TEXT_LAYER"
    assert trigger_parse_failed()["error_code"] == "PARSE_FAILED"
    assert len(all_states()) == 4

def test_value_empty_on_refuse():
    for state in all_states():
        assert trigger(state)["value"] == ""

def test_error_codes_stable():
    assert trigger("ambiguous")["error_code"] == "AMBIGUOUS"

def test_state_not_advanced():
    """失败后停在拒判态，不推进到 confirmed / written_back。"""
    result = trigger("unavailable")
    state = {"value": result["state"]}
    state["value"] = "confirmed" if False else state["value"]
    assert state["value"] not in ("confirmed", "written_back")
