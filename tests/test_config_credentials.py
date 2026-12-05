"""任务 47：凭据缺失显式非零退出 + 水位推进。"""
import os
import pytest
from report_lookup.config import Settings, missing, require, MissingCredential, load_watermark, save_watermark

def test_missing_lists_items():
    os.environ.pop("region_platform_token", None)
    assert "region_platform_token" in missing(["region_platform_token"])

def test_require_raises():
    os.environ.pop("region_platform_token", None)
    with pytest.raises(MissingCredential) as e:
        require(["region_platform_token"])
    assert "region_platform_token" in str(e.value)

def test_require_model():
    s = Settings()
    with pytest.raises(MissingCredential):
        s.require_model()

def test_watermark_advance(tmp_path):
    assert load_watermark(tmp_path)==""
    save_watermark(tmp_path, "2026-09-15T00:00:00Z")
    assert load_watermark(tmp_path)=="2026-09-15T00:00:00Z"
