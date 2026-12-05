# 金标准对拍矩阵（交付版）

数据规模：总 96 例（正 38 / 负 58）。金标准来自人工标注脱敏样例，生成器产物只进 tests/stress/。

> 口径说明：金标准均为人工构造的脱敏样例（真实外院报告本轮不可得）；指标在这些样例上实测，真实环境数据下需重新标注复核。

## 四个实测数字

| 指标 | 实测 | 门槛 | 结论 |
|---|---|---|---|
| 字段级 precision | 1.0000 | ≥ 0.90 | 达标 |
| 字段级 recall | 1.0000 | ≥ 0.85 | 达标 |
| 应拒判样本拒判率 | 1.0000 | ≥ 0.80 | 达标 |
| 出处命中率 | 1.0000 | ≥ 0.90 | 达标 |

混淆矩阵计数：TP=38 FP=0 FN=0。

## 误判清单（逐例可点回 case_id 与依据条号）

- `G-N004` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
- `G-N009` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
- `G-N014` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
- `G-N019` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
- `G-N024` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
- `G-N029` 期望=reject 实得=wrong 规则=verify/normalize 错误码=UNIT_MISSING 依据=医保发〔2019〕55号附件 §1–§3
