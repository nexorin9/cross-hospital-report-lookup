"""任务 51：4xx 不重试 / 5xx 退避入队 / 重投幂等。"""
from report_lookup.publish.retry_queue import submit_with_retry, RetryQueue, RetryItem, is_retryable

def test_4xx_no_retry():
    calls={"n":0}
    def send():
        calls["n"]+=1; return 400
    r = submit_with_retry(send)
    assert r["attempts"]==1 and calls["n"]==1

def test_5xx_retry_then_queue():
    calls={"n":0}
    def send():
        calls["n"]+=1; return 503
    r = submit_with_retry(send, max_attempts=3)
    assert r["attempts"]==3 and r["queued"] is True

def test_retry_queue_keeps_idempotency_key(tmp_path):
    q = RetryQueue(tmp_path/"q.jsonl")
    q.push(RetryItem("R1","idemkey","5xx",3))
    items=q.items()
    assert items[0].idempotency_key=="idemkey"

def test_is_retryable():
    assert is_retryable(503) and is_retryable(429)
    assert not is_retryable(400) and not is_retryable(409)
