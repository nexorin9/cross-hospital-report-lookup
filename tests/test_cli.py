"""任务 13：CLI 四子命令 + --json。"""
import json
from pathlib import Path
from report_lookup.cli import build_parser, main as cli_main

FIX = Path(__file__).resolve().parent / "fixtures"

def test_help_lists_subcommands():
    p = build_parser()
    help_text = p.format_help()
    for cmd in ("scan","run","submit","report"):
        assert cmd in help_text

def test_scan_json(capsys):
    assert cli_main(["scan","-i",str(FIX),"--json"])==0
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["total"]>=1

def test_run_json(capsys, tmp_path):
    assert cli_main(["run","-i",str(FIX),"-o",str(tmp_path/"o"),"--json"])==0
    data = json.loads(capsys.readouterr().out)
    assert "total" in data and "successful" in data

def test_report_reads_summary(tmp_path, capsys):
    cli_main(["run","-i",str(FIX),"-o",str(tmp_path/"o")])
    capsys.readouterr()  # 丢弃 run 的 stdout
    assert cli_main(["report","-i",str(tmp_path/"o"),"--json"])==0
    data=json.loads(capsys.readouterr().out)
    assert data["total"]>=1 and "rejected_list" in data

def test_log_json_parseable(tmp_path):
    out=tmp_path/"o"
    cli_main(["run","-i",str(FIX),"-o",str(out)])
    log=json.loads((out/"run.log.json").read_text(encoding="utf-8"))
    assert "error_code_counts" in log and "csv_rows" in log
