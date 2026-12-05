"""服务提供侧引文导出（任务 22）：依据条号随证据同行。

引文注册表：口径 id → 条文出处（文件名 + 文号 + 条号 + 原文摘录）。
引文缺失或依据文件不存在时明确报错，不臆造条文。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

BASIS_FILE = "domain/corpus/regulation/regulation_735_医疗保障基金使用监督管理条例.txt"


@dataclass(frozen=True)
class CitationEntry:
    rule_id: str
    file: str
    document_no: str
    article: str
    excerpt: str


# 引文注册表（摘录逐字来自依据文件，见 test_verify_citations 对文件校验）
REGISTRY: Dict[str, CitationEntry] = {
    "OVERCHECK": CitationEntry(
        rule_id="OVERCHECK",
        file=BASIS_FILE,
        document_no="国务院令第735号",
        article="第三十八条（二）",
        excerpt="违反诊疗规范过度诊疗、过度检查、分解处方、超量开药、重复开药或者提供其他不必要的医药服务",
    ),
    "OVERCHECK_PROVIDER": CitationEntry(
        rule_id="OVERCHECK_PROVIDER",
        file=BASIS_FILE,
        document_no="国务院令第735号",
        article="第十五条",
        excerpt="不得违反诊疗规范过度诊疗、过度检查、分解处方、超量开药、重复开药",
    ),
}


def get(rule_id: str, corpus_root: Optional[Path] = None) -> CitationEntry:
    """取引文；依据文件不存在或口径未注册时明确报错，不臆造。"""
    if rule_id not in REGISTRY:
        raise KeyError("未注册的口径 id：%s" % rule_id)
    entry = REGISTRY[rule_id]
    root = corpus_root or Path(".")
    basis_path = root / entry.file
    if not basis_path.exists():
        # 允许以文件名在任意语料子目录下找到（跨部署布局）
        matches = list(root.rglob(Path(entry.file).name))
        if not matches:
            raise FileNotFoundError("依据文件不存在：%s" % entry.file)
    return entry


def attach(rule_id: str, evidence: Dict, corpus_root: Optional[Path] = None) -> Dict:
    """把口径 id 与条号随证据同行输出。"""
    entry = get(rule_id, corpus_root)
    result = dict(evidence)
    result["rule_id"] = entry.rule_id
    result["article"] = entry.article
    result["document_no"] = entry.document_no
    result["basis"] = "%s %s" % (entry.document_no, entry.article)
    return result
