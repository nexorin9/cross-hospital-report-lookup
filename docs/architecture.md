# 架构与数据流

## 主路径

```
共享目录新增外院文件 → run（增量跳过未变）
→ 分模态解析（页级出处链：内容分离 → 页码映射 → 字段级下沉）
→ 字段抽取（含出处）→ 判定内核（编码三层 + 过度检查 + 拒判四态）
→ 调阅包（Markdown / CSV / 静态 HTML + 拒判清单）
→ 管理员逐条勾选确认 → submit（幂等回写 shared-reports/{id}/extractions）
→ 区域平台成为权威状态
```

## 状态机

`extracted → needs_review → confirmed → written_back`；另有 `rejected` / `unavailable` 终态。
非法转换一律拒绝并写结构化错误码，不静默改状态；只有 `confirmed` 字段可回写。

## 审计链

- 每条字段自带出处四元组（文件 · 页 · 块 · 片段）；
- 每次模型调用留七项元数据（model_calls.jsonl）：ts / model / prompt_version / block_ids /
  latency_ms / tokens / result_hash / tolerant_level；
- 每次跑批产出 `runs/<run_id>/manifest.json`：逐文件状态 / 耗时 / 错误码 / 模型调用数 /
  依据条号 / 结果哈希；
- 解析前脱敏遮蔽层，产物只保留 report_id + 块 id + 页码 + 片段 + 结构化字段，遮蔽条数进清单但不含原文。

## 出处链（三段，对照源实现 utils.py:175/:244/:437）

1. 内容分离：`parse/blocks.py` 切块 + 页码索引（页码拿不到写 None，跳过不猜）；
2. 页码映射：`parse/page_map.py` 把区间重表达到规范化文本坐标，定位不到跳过；
3. 字段级下沉：`parse/citation.py` 按候选一致性标注 —— 候选页集合 size != 1 即 ambiguous 不出值；
   叠加值↔片段一致性（verify/normalize）与版式伪影剔除（parse/artifact）。

## 关键不变量

1. 幂等键 `sha256(source_sha256|model|prompt_version)`，同键重复提交不产生第二份记录；
2. 状态校验：非法转换被拒，状态不被静默推进；
3. 失败不静默改数据：拒判态字段值为空，不保留半成品，不推进到 confirmed/written_back；
4. 增量跳过：内容 sha256 + model + prompt_version 三者不变才跳过；
5. 凭据缺失显式非零退出，不降级到本地样例跑假成功。
