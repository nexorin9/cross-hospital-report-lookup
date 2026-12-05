"""任务 4/17/57：金标准完整性与生成器零污染。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "gold"

def load_cases():
    return [json.loads(p.read_text(encoding="utf-8")) for p in (GOLD/"cases").glob("*.json")]

def test_gold_count_and_negative_ratio():
    cases = load_cases()
    assert len(cases) >= 80, "金标准应 ≥80 例"
    neg = sum(1 for c in cases if c["is_negative"])
    assert neg / len(cases) >= 0.5

def test_each_case_has_required_fields():
    cases = load_cases()
    for c in cases:
        for key in ("case_id", "input", "expected_verdict", "expected_basis", "is_negative", "source_ref"):
            assert key in c and c[key] != "", "%s 缺 %s" % (c.get("case_id"), key)

def test_negative_tiers_covered():
    kinds = {c["negative_kind"] for c in load_cases() if c["is_negative"]}
    for tier in ("should_reject", "should_wrong"):
        assert tier in kinds

def test_coverage_and_annotation_docs():
    assert (GOLD/"coverage.md").exists()
    assert (GOLD/"ANNOTATION.md").exists()
    assert "防泄漏" in (GOLD/"ANNOTATION.md").read_text(encoding="utf-8")

def test_stress_separate_from_gold():
    stress = ROOT / "stress"
    assert stress.exists()
    assert len(list(stress.glob("ST*.txt"))) >= 200
    # 压力集文件名前缀 ST 与金标准 G- 物理分开
    assert all(p.name.startswith("G-") for p in (GOLD/"cases").glob("*.json"))

def test_samples_count():
    samples = list((ROOT/"samples").glob("S*.txt")) + list((ROOT/"samples").glob("S*.pdf"))
    assert len(samples) >= 60
