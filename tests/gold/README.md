# 金标准夹具 tests/gold/

判定质量的**唯一证据来源**。每例一份 JSON，字段：

| 字段 | 含义 |
|---|---|
| case_id | 用例唯一 id（G-P 正 / G-N 拒判 / G-W 应判错 / G-M 多模态） |
| input | 脱敏外院报告文本（带 `<<PAGE n>>` 页标记；无文本层/加密件为占位描述） |
| expected_verdict | 期望判定：pass / reject / wrong |
| expected_basis | 依据（文件 + 文号 + 条款），逐例可回指 |
| is_negative | 是否负样本 |
| negative_kind | 负样本分档：版式歧义 / 无文本层 / 加密件 / 缺列 / 多表头 / 应判错三档 |
| source_ref | 标注来源（人工标注 + 机构版式 + 脱敏说明） |
| expected_citation | 期望出处（page / block_type） |
| expected_fields | 期望抽出的字段（name / value） |

## 防泄漏

- 本目录**只放人工标注的脱敏样例**，患者标识一律 `<已脱敏>` / `<机构名已脱敏>` 占位。
- `scripts/gen_samples.py` 生成的样例只进 `tests/samples/` 与 `tests/stress/`，**零污染金标准**。
- 生成器产物不得进入本目录；`test_gold_integrity` 会核对用例数与负样本占比。

## 判定门槛（spec.md）

字段级 precision ≥ 0.90、recall ≥ 0.85；应拒判样本拒判率 ≥ 0.80；出处命中率 ≥ 0.90。
四数落 `reports/gold-matrix.md`，与金标准一并留存，清理任务不得删除。
