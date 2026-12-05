"""三套中文提示模板 + prompt_version（任务 36）。

对照参考实现 `raganything/prompts_zh.py` 的中文 JSON 模板写法，
改写为报告口径：表格取值 / 图像所见 / 结论归位三路，输出 JSON 结构固定。
每套带 prompt_version，参与解析缓存键与回写幂等键 sha256(source_sha256|model|prompt_version)。
"""

from __future__ import annotations

from typing import Dict

PROMPT_VERSION = "v1.0.0"

TABLE_TEMPLATE = """你是医院外院报告结构化助手。请从下面的检验表格块中抽取字段，只搬运原文已有信息。
输出严格 JSON：{"fields":[{"name":"项目名","value":"结果","unit":"单位","ref_range":"参考区间","block_id":"块id"}]}
规则：不猜值、不补单位、不输出诊断或治疗建议；缺项留空字符串。
表格块：
{block_text}
"""

IMAGE_TEMPLATE = """你是医院外院报告结构化助手。请描述影像/超声图像块里的「所见」（客观描述）。
输出严格 JSON：{"fields":[{"name":"图像所见","value":"所见描述","block_id":"块id"}]}
规则：只描述可见所見，不给诊断、分期、治疗建议；无图像内容时返回空 fields。
图像块：
{block_text}
"""

CONCLUSION_TEMPLATE = """你是医院外院报告结构化助手。请把报告里的结论段归位到统一字段。
输出严格 JSON：{"fields":[{"name":"外院结论","value":"结论原文","block_id":"块id"}]}
规则：逐字搬运结论原文，不改写、不输出诊断或治疗建议；找不到返回空 fields。
文本块：
{block_text}
"""

TEMPLATES: Dict[str, str] = {
    "table": TABLE_TEMPLATE,
    "image": IMAGE_TEMPLATE,
    "conclusion": CONCLUSION_TEMPLATE,
}


def render(kind: str, block_text: str) -> str:
    """渲染模板：block_text 用 JSON 转义后填入，避免提示注入。"""
    import json
    template = TEMPLATES.get(kind)
    if template is None:
        raise KeyError("未知提示模板：%s" % kind)
    return template.replace("{block_text}", json.dumps(block_text, ensure_ascii=False))


def versioned_key(source_sha256: str, model: str) -> str:
    """解析缓存键 / 回写幂等键：sha256(source_sha256|model|prompt_version)。"""
    import hashlib
    raw = "%s|%s|%s" % (source_sha256, model, PROMPT_VERSION)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def bump_version(old: str) -> str:
    """模板变更时 bump 版本（测试用：验证版本变化 → 缓存键变化）。"""
    parts = old.lstrip("v").split(".")
    return "v%d.%d.%d" % (int(parts[0]), int(parts[1]) + 1, int(parts[2]) if len(parts) > 2 else 0)
