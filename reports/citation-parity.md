# 出处链与源实现逐块对拍

对照源 `github_ref/rag-anything/raganything/utils.py:175/:244/:437` 三段页级标注，
与 `report_lookup/parse/blocks.py + page_map.py` 在本样本上逐块比对 (page_idx, block_type)。

- 源实现块数：3
- 本产品块数：3
- 未解释差异数：0

## 差异逐条说明

无差异。本产品把块级页码下沉到字段级（任务 7/26），并对版式伪影做了额外剔除（任务 28）；
在无伪影的对齐样本上，(page_idx, block_type) 与源实现逐块一致。
