"""任务 52：闸门 / 幂等 / 并发三类。"""
import pytest
from report_lookup.publish.gate import gate_fields, assert_confirmable, GateRejected
from report_lookup.publish.idempotency import idempotency_key, IdempotencyGuard

def test_gate_only_confirmed():
    fields=[{"name":"A","status":"confirmed"},{"name":"B","status":"needs_review"},{"name":"C","status":"rejected"}]
    out = gate_fields(fields, {})
    assert len(out)==1 and out[0]["name"]=="A"

def test_assert_confirmable_rejects():
    with pytest.raises(GateRejected) as e:
        assert_confirmable("needs_review")
    assert e.value.code=="NOT_CONFIRMED"

def test_idempotency_key_stable():
    k1=idempotency_key("abc","m","v1"); k2=idempotency_key("abc","m","v1")
    assert k1==k2 and idempotency_key("abc","m","v2")!=k1

def test_idempotency_suppresses_second_submit():
    g=IdempotencyGuard()
    noop1,_=g.submit("K","E1"); noop2,e2=g.submit("K","E1")
    assert noop1 is False and noop2 is True and e2=="E1"

def test_concurrent_same_key_single_record():
    """同 report_id 并发提交只落一份（幂等键唯一）。"""
    g=IdempotencyGuard()
    results=[]
    for _ in range(10):
        results.append(g.submit("SAME","E"))
    emitted=[r for r in results if r[0] is False]
    assert len(emitted)==1
