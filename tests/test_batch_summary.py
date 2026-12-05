"""任务 11：四态计数 + 单文件失败不影响其余。"""
import time
from report_lookup.ingest.dir_adapter import ScannedFile
from report_lookup.orchestrator.batch import run_batch_concurrent, DocumentResult, STATUS_SUCCESS, STATUS_FAILED

def _files(n):
    return [ScannedFile(None, "f%d.txt"%i, ".txt", "%032d"%i, 1) for i in range(n)]

def test_four_state_counts():
    def proc(s):
        if "f0" in s.display_name: return DocumentResult("r","f0",STATUS_FAILED,error_code="X")
        if "f1" in s.display_name: return DocumentResult("r","f1","rejected",error_code="no_text_layer")
        return DocumentResult("r",s.display_name,STATUS_SUCCESS)
    s = run_batch_concurrent(_files(5), workers=2, processor=proc)
    assert s.total==5 and s.failed==1 and s.rejected==1 and s.successful==3
    assert s.successful+s.failed+s.skipped+s.rejected==s.total

def test_one_failure_does_not_block_others():
    def proc(s):
        if "f2" in s.display_name: raise RuntimeError("boom")
        return DocumentResult("r",s.display_name,STATUS_SUCCESS)
    s = run_batch_concurrent(_files(5), workers=2, processor=proc)
    assert s.failed==1 and s.successful==4

def test_success_rate_counts_skipped():
    def proc(s):
        if "f0" in s.display_name: return DocumentResult("r","f0","skipped")
        return DocumentResult("r",s.display_name,STATUS_SUCCESS)
    s = run_batch_concurrent(_files(4), processor=proc)
    assert s.success_rate==100.0
