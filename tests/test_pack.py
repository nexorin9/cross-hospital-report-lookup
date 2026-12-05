"""任务 13：三种产物格式（Markdown / CSV / 静态 HTML）。"""
import csv
from pathlib import Path
from report_lookup.cli import main as cli_main
from report_lookup.models import ReportDocument, Field, Citation, Rejected
from report_lookup.pack.markdown_pack import write_markdown, render_markdown, distribution_line
from report_lookup.pack.csv_pack import write_csv
from report_lookup.pack.html_pack import sample_batch, render_pack, write_pack

FIX = Path(__file__).resolve().parent / "fixtures"

def _doc():
    f = Field("R1","外院结论","血常规正常",citation=Citation("r.pdf",1,"text","b0001","诊断意见: 血常规正常"),basis="国务院令第735号 第十五条")
    return ReportDocument("R1",source_sha256="abc",fields=[f],rejected=[Rejected("R1","项目","原因","AMBIGUOUS")])

def test_markdown_has_citation_and_basis():
    md = render_markdown([_doc()], {"total":1,"successful":1,"failed":0,"skipped":0,"rejected":0})
    assert "b0001" in md and "国务院令第735号" in md
    assert "四态分布" in md and "| 项目 |" in md

def test_csv_columns(tmp_path):
    p = tmp_path/"f.csv"
    n = write_csv(p, [_doc()])
    with p.open(encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    assert n==1 and len(rows)==1 and rows[0]["block_id"]=="b0001"

def test_html_self_contained(tmp_path):
    html = render_pack(sample_batch(file_count=3))
    assert "<style" in html and "<svg" in html and "http://" not in html.split("<style")[0]
    p = write_pack(tmp_path/"p.html", sample_batch(file_count=3))
    assert p.exists()

def test_run_emits_three_formats(tmp_path):
    out = tmp_path/"out"
    assert cli_main(["run","-i",str(FIX),"-o",str(out)])==0
    assert (out/"fields.csv").exists()
    assert (out/"调阅包.md").exists()
    assert (out/"summary.json").exists()

def test_distribution_line():
    s = distribution_line({"total":10,"successful":8,"failed":1,"skipped":1,"rejected":0})
    assert "成功 8" in s and "80%" in s
