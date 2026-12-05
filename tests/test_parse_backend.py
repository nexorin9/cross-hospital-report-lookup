"""任务 32：可插拔解析后端四类用例。"""
from pathlib import Path
from report_lookup.parse import backend
from report_lookup.parse.backend import BackendSpec, register, get, supports, parse_with, install_default

def test_register_and_lookup():
    spec = BackendSpec("fake", lambda p: ([], True, "ok"), {"text_layer"})
    register(spec)
    assert get("fake").name == "fake"
    assert "fake" in backend.list_backends()

def test_default_backend_installed():
    install_default()
    assert "default_text_layer" in backend.list_backends()
    assert supports("default_text_layer", "text_layer")

def test_missing_backend_error_code(tmp_path):
    blocks, err = parse_with("no_such_backend", tmp_path / "x.txt")
    assert blocks == [] and err == "BACKEND_NOT_FOUND"

def test_capability_mismatch(tmp_path):
    register(BackendSpec("text_only", lambda p: ([], True, "ok"), {"text_layer"}))
    blocks, err = parse_with("text_only", tmp_path / "x.txt", required_capabilities=("image",))
    assert blocks == [] and err == "CAPABILITY_MISMATCH"

def test_default_backend_produces_blocks(tmp_path):
    p = tmp_path / "r.txt"
    p.write_text("<<PAGE 1>>\n诊断意见: 正常\n", encoding="utf-8")
    blocks, note = parse_with("default_text_layer", p)
    assert blocks and blocks[0].page == 1
