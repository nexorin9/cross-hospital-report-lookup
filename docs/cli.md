# CLI 全量参考

入口：`python -m report_lookup <子命令> [参数]`（安装后用 `report-lookup` 同义）。

## scan — 列待处理文件

```
python -m report_lookup scan --input tests/fixtures [--json]
```
只列文件名 / sha256 / 大小 / 后缀，不解析内容。`--json` 输出机器可读 `{"total":N,"files":[...]}`。

## run — 跑批出包

```
python -m report_lookup run --input tests/fixtures --out out/ [--json]
```
输入目录支持目录投递形态（原始文件 + 可选 manifest.csv）。产物：

| 文件 | 内容 |
|---|---|
| `fields.csv` | 字段级 CSV（10 列：report_id / name / value / unit / ref_range / file / page / block_id / snippet / status） |
| `调阅包.md` | Markdown 调阅包（字段 + 出处 + 依据条号 + 四态分布条） |
| `summary.json` | 四态汇总 + 每份耗时 + 错误 |
| `run.log.json` | 结构化运行日志（错误码计数 / CSV 行数，可被 jq 解析） |

`--json` 把四态汇总打到标准输出，供运维与上游编排调用。

## render — 导出包静态 HTML 预览

```
python -m report_lookup render --fixture tests/fixtures --out out/preview.html
```
只数 fixture 目录文件数用于批次头，不解析内容；渲染自包含静态 HTML（令牌 + 图标内联）。

## submit — 幂等回写 confirmed

```
export region_platform_base_url=https://region.example
export region_platform_token=xxx
python -m report_lookup submit --input out/ --out out/ [--json]
```
读 `confirmed.json` 只提交 `status=confirmed` 字段；幂等键 `sha256(source_sha256|model|prompt_version)`；
平台 409 视为幂等 no-op。**缺凭据显式非零退出（退出码 3），不降级到本地样例**。

## report — 四态汇总与拒判清单

```
python -m report_lookup report --input out/ [--json]
```
读 `summary.json`，打印四态计数 + 拒判清单（错误码 + 文件 + 原因）。

## 凭据位（全部环境变量）

`region_platform_base_url` / `region_platform_token` / `region_db_dsn` / `model_base_url` /
`model_api_key` / `model_name` / `model_timeout`。缺相应凭据时真实路径显式非零退出，
不静默降级。

## 错误码汇总

| 类别 | 错误码 | 含义 |
|---|---|---|
| 拒判 | NO_TEXT_LAYER / PARSE_FAILED / AMBIGUOUS / UNAVAILABLE | 读不出 / 读出来有歧义 |
| 网关 | TIMEOUT / CONNECTION_REFUSED / HTTP_ERROR / UNPARSEABLE / SCHEMA_INVALID | 模型调用失败语义 |
| 回写 | ILLEGAL_TRANSITION / NOT_CONFIRMED | 状态机 / 闸门 |
