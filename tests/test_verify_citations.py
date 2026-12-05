"""任务 22：引文注册表三类用例。"""
from pathlib import Path
import pytest
from report_lookup.verify.citations import get, attach, REGISTRY

ROOT = Path(__file__).resolve().parents[2]  # round 根（domain 在其下）

def test_citation_resolvable():
    entry = get("OVERCHECK", ROOT)
    assert entry.document_no == "国务院令第735号"
    assert "三十八" in entry.article or "第三十八条" in entry.article

def test_excerpt_matches_source():
    entry = get("OVERCHECK", ROOT)
    # get() 已验证依据文件可达（直接路径或 rglob），这里读取实际存在的那份
    direct = ROOT / entry.file
    path = direct if direct.exists() else next(ROOT.rglob(Path(entry.file).name))
    text = path.read_text(encoding='utf-8', errors='ignore')
    assert entry.excerpt in text, "引文摘录须与依据文件一致"

def test_missing_source_raises():
    with pytest.raises(KeyError):
        get("NOT_REGISTERED", ROOT)

def test_attach_rule_id_and_article():
    ev = attach("OVERCHECK", {"name": "血常规"}, ROOT)
    assert ev["rule_id"] == "OVERCHECK"
    assert "国务院令第735号" in ev["basis"]
