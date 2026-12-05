# 脱敏输出样例

## 字段级 CSV（fields.csv）

| report_id | name | value | unit | ref_range | file | page | block_id | snippet | status |
|---|---|---|---|---|---|---|---|---|---|
| unlinked:7b09 | 外院结论 | 血常规未见明显异常 | | | 外院检验报告_社区中心.txt | 2 | b0004 | 诊断意见: 血常规未见明显异常 | extracted |
| unlinked:7b09 | 外院所见 | 肝脏表面光整 | | | 报告.txt | 1 | b0001 | 超声所见: 肝脏表面光整 | extracted |

> 每条字段自带「文件 · 页 · 块 · 片段」四元组；患者标识一律占位，不含可识别明细。

## 终端跑批汇总

```
外院检查报告调阅 · 跑批汇总
  文件总数      : 3
  成功 / 失败 / 跳过 / 拒判 : 2 / 0 / 0 / 1
  抽取字段行数  : 3
  [rejected] 外院影像报告_扫描件.pdf — no_text_layer PDF 无文本层（需 OCR 或人工补录）
```

## Markdown 调阅包片段

```
## 四态分布
成功 2 (67%) | 跳过 0 (0%) | 失败 0 (0%) | 拒判 1 (33%)

| 项目 | 结果 | 出处（文件·页·块） | 依据条号 |
| 外院结论 | 血常规未见明显异常 | 外院检验报告.txt · 2 · b0004 | 国务院令第735号 第十五条 |
```

## 回写载荷（POST /extractions，节选）

```json
{
  "report_id": "R1",
  "source_sha256": "abc...",
  "parse_status": "success",
  "fields": [{"name": "外院结论", "value": "血常规未见异常",
              "citation": {"file": "r.pdf", "page": 2, "block_id": "b0004", "snippet": "..."}}],
  "rejected": [], "model_calls": [], "prompt_version": "v1.0.0"
}
```
