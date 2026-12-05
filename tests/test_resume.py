"""任务 50：断点续跑 + 批内失败隔离。"""
from report_lookup.orchestrator.manifest import RunManifest, FileRecord
from report_lookup.orchestrator.resume import resume_run

def test_resume_skips_completed():
    m = RunManifest("run1",[FileRecord("R1","r1","success")])
    processed = {"n":0}
    def proc(rid, fn):
        processed["n"]+=1
        return FileRecord(rid,fn,"success")
    r = resume_run(m, [("R1","r1"),("R2","r2")], proc)
    assert r.skipped==1 and processed["n"]==1

def test_failure_isolated_and_not_advanced():
    m = RunManifest("run1",[])
    def proc(rid, fn):
        if rid=="R3": raise RuntimeError("boom")
        return FileRecord(rid,fn,"success")
    r = resume_run(m, [("R1","r1"),("R2","r2"),("R3","r3"),("R4","r4")], proc)
    assert len(r.failed)==1 and r.failed[0].report_id=="R3"
    assert r.failed[0].status=="failed"
    assert sum(1 for rec in m.records if rec.status=="success")==3
