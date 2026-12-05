# 外院检查报告调阅

> 共享目录里新到一批外院检查报告，管理员跑一条命令拿到《外院检查报告调阅包》：每条结论都标着「出自哪个文件 · 第几页 · 第几块 · 原文哪一句」，人工逐条确认后再幂等回写区域平台。

外院已经做过的检查，本院医生开单前常常查不到；查到了，又说不清「这句结论是从哪一页抄来的」。本工具只做一件事：把外院报告里**已经写着的**检验项目与结论逐字整理成字段表，并把每条字段钉回原文位置（文件 · 页 · 块 · 片段）。不生成诊断、不给治疗建议、不改任何临床状态。

## 适用场景 / 目标岗位

| 岗位 | 什么时候用 | 得到什么 |
|------|------------|----------|
| 信息科共享目录管理员 | 区域平台当日新文件投递到共享目录后，日频跑一次批处理 | 一份字段级调阅包 + 成功 / 失败 / 跳过 / 拒判四态汇总，拒判文件单独列出原因码 |
| 门诊 / 影像 / 检验医生 | 开检查单前想确认「外院是不是已经做过了」 | 按项目名与结论筛出的字段表，每行带「文件 · 页 · 块」锚点，点开就是原件那一页 |
| 医保办 / 医务科 | 抽查外院检查的重复开单 | 字段级出处与依据条号，可逐条回指原件核对，不用凭印象认定重复 |

## 能力要点

- **每条结论都能点回原文**：字段与「文件 · 第几页 · 第几块 · 原文片段」一起落盘，人工复核从「重读全文」变成「点开一条链接」。
- **读不出来就说读不出来**：扫描件、无文本层文件、结论段歧义，一律判拒判并给稳定原因码，**不产出空字段假装成功**。
- **坏文件不拖垮整批**：单份文件解析异常单独记账，其余文件照常产出；四态计数写进汇总，管理员一眼看出哪几份要人看一眼。
- **文件名乱码也不丢**：共享盘常见的 GB18030 文件名与 GBK 内容自动解码，解不开就转义展示，不抛栈、不整批报错。
- **没有台账就不猜关联**：目录里没有平台下发的关联清单时，字段标 `unlinked`，不猜报告编号，等平台侧补齐再回写。
- **只搬运，不判断**：外院写了什么就呈现什么，不改写措辞、不推断病情、不给建议，最终能不能免做由医生判。

## 快速开始

### 依赖

- Python **3.10+**（运行期只用标准库，院内离线主机可零依赖运行；开发测试依赖 pytest）
- 开发依赖：`pytest`（`pip install -e ".[dev]"`）

### 安装

```bash
cd cross-hospital-report-lookup
python3 -m venv .venv && source .venv/bin/activate
pip install -e .            # 可编辑安装（src/ 布局）
```

免安装方式（不装包，直接跑）：

```bash
PYTHONPATH=src python3 -m report_lookup run --input tests/fixtures/ --out out/
```

### 配置

本地目录投递跑批**无需任何配置**，也没有凭据要求。接入区域平台后，凭据一律从环境变量读，缺失即显式非零退出，不静默降级到本地样例：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `region_platform_base_url` | 无（必填） | 区域共享平台地址；缺失时报出缺项并非零退出 |
| `region_platform_token` | 无（必填） | 平台访问令牌，走 `Authorization: Bearer` |
| `region_db_dsn` | 无（必填） | 只读视图连接串，须使用只读账号 |
| `model_base_url` / `model_api_key` / `model_name` / `model_timeout` | 无（模型网关就绪后必填） | 院内自建推理网关的 OpenAI-compatible 配置 |

### 构建与验证

```bash
pip install -e ".[dev]"
python3 -m pytest -q                      # 全量验收：出处链、判定、适配、回写、导出
python3 scripts/make_fixtures.py          # 重新生成脏样本（含无文本层 PDF）
python3 -m report_lookup run --input tests/fixtures/ --out out/   # 跑一条真命令看产物
```

### 主命令速查

```bash
python3 -m report_lookup run --input tests/fixtures/ --out out/   # 跑批：解析外院报告并出字段表
python3 -m report_lookup run --input <共享目录> --out out/ --json # 同一批次，附带机器可读汇总
python3 -m pytest -q                                                # 跑验收用例
```

## 命令 / API / 配置说明

> 全量参考外移：CLI 全部子命令与参数见 [`docs/cli.md`](docs/cli.md)，脱敏输出样例见 [`docs/examples.md`](docs/examples.md)，状态机 / 审计链 / 出处链见 [`docs/architecture.md`](docs/architecture.md)。本节只留速查。

### 关键配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `--input` / `-i` | 必填 | 输入目录：共享目录投递形态（一个机构一个子目录或当日批次目录） |
| `--out` / `-o` | `out` | 输出目录，产物为 `fields.csv` 与 `summary.json` |
| `--json` | 关闭 | 开关：把整批汇总以 JSON 打到标准输出，供上游编排取用 |
| `REPORT_LOOKUP_ASSETS_DIR` | 无 | 覆盖导出包样式资产目录；**凭据位一律用环境变量**，不写配置文件 |

### CLI 子命令 / 接口端点

| 命令或路径 | 用途 | 关键参数 |
|------------|------|----------|
| `report_lookup run` | 跑批：解析外院报告，产出字段级 CSV 与四态汇总 | `--input`、`--out`、`--json` |
| `report_lookup scan` | 列待处理文件 | `--input`、`--json` |
| `report_lookup submit` | 幂等回写已确认字段到区域平台 | `--input`、`--out`、`--json` |
| `report_lookup report` | 输出四态汇总与拒判清单 | `--input`、`--json` |
| `GET {region_platform_base_url}/api/v1/shared-reports` | 正式接口取数形态 | `since`、`org_id`、`Authorization: Bearer` |
| `POST {region_platform_base_url}/api/v1/shared-reports/{report_id}/extractions` | 回写抽取结果 | `Idempotency-Key`、`report_id`、`source_sha256`、`fields[]` |

### 错误与降级

| 场景 | 表现 | 处理方式 |
|------|------|----------|
| 无文本层扫描件 | 该文件判拒判，字段数为 0 | 记录原因码 `no_text_layer`，进拒判清单，不产出空值字段 |
| 同一段落出现在多个块 | 字段不出值 | 判 `ambiguous`，保留出处候选，进人工确认清单 |
| 文件名 / 内容不是 UTF-8 | 自动按 GB18030 兜底解码 | 解不开则转义展示，不抛栈、不丢文件 |
| 单份文件解析异常 | 该文件判失败，其余照常产出 | 记录异常类型与文件名，计入 `errors` 汇总 |
| 缺平台凭据 | 进程非零退出 | 报出缺哪个变量，退出前不产生任何半份产物 |
| 目录为空或不存在 | 退出码非 0 | 打印原因（目录不存在 / 不是目录） |

### 对接现有系统

本产品只与**区域共享平台**交互（读 + 写），不直连 HIS / 电子病历 / 医保结算，也不改任何临床状态。三种入站形态最终产出同一份内部结构：

| 形态 | 取数方式 | 凭据来源 | 当前进度 |
|------|----------|----------|----------|
| 正式接口 | `GET /api/v1/shared-reports?since=&org_id=`，Bearer 认证 | `region_platform_base_url` / `region_platform_token` | 已落地 |
| 文件投递 | 共享目录 `<org_id>/<YYYYMMDD>/` + `manifest.csv` | 目录读权限 | 已落地（含 manifest 关联与缺列失败路径） |
| 只读视图 | 只读 SQL 直连视图 `V_SHARED_REPORT` | `region_db_dsn`（只读账号） | 已落地（含列名变更与权限错误路径） |

出站回写契约：`POST /api/v1/shared-reports/{report_id}/extractions`，头部带 `Authorization: Bearer` 与 `Idempotency-Key: sha256(source_sha256|model|prompt_version)`，请求体含 `report_id` / `source_sha256` / `parse_status` / `fields[]` / `rejected[]` / `model_calls[]` / `prompt_version`；平台返回 409 视为幂等 no-op 而非错误。

## 典型场景

### 场景 1：共享目录管理员日频跑批

1. 区域平台把当日外院文件投递到共享目录。
2. 管理员在院内主机上跑一条命令。
3. 得到字段表与四态汇总；拒判文件按原因码单列，当天要补录的清单一眼可见。

```bash
cd cross-hospital-report-lookup
python3 -m report_lookup run --input /srv/shared-reports-inbox/20260918 --out out/ --json
```

### 场景 2：医生开单前查外院结论

1. 医生在本院系统里看到患者带有一张外院检验单，想确认「血糖是否已查过」。
2. 管理员把当批字段表给到科室，或由医生在共享目录里按项目名筛。
3. 每行都带「文件 · 页 · 块」，点开就是原件那一页那一行。

```bash
grep '血糖' out/fields.csv            # 按项目名定位外院做过的项
cut -d, -f2,3,6,7,9 out/fields.csv     # 结论 / 出处文件 / 页码 / 原文片段
```

### 场景 3：医保办抽查重复开单

1. 医保办拿到一批外院检查清单，核对本院是否重复开单。
2. 在字段表里按项目名与机构筛查，把命中行连同出处一起导出。
3. 每条都能回指原件页码，争议条目拿得出依据，而不是凭印象认定。

```bash
awk -F, '$2 ~ /外院结论/ {print $1, $7, $8, $9}' out/fields.csv   # 结论类条目 + 页码 + 片段
```

## 输出样例

### 字段级 CSV（`out/fields.csv`）

```csv
report_id,name,value,unit,ref_range,file,page,block_id,snippet,status
unlinked:7b09795e88c8,外院结论,2 型糖尿病；轻度贫血。建议 2 周后复查血常规。,,,外院检验报告_社区中心_文本层.txt,2,b0004,诊断意见：2 型糖尿病；轻度贫血。建议 2 周后复查血常规。,extracted
unlinked:f4c97c664396,外院所见,肝脏表面光整，实质回声增粗，肝内可见数个低回声结节，最大者约 0.8cm；胆囊壁毛糙，腔内未见结石。,,,鄞州鄞江社区卫生服务中心检验报告.txt,1,b0001,所见：肝脏表面光整，实质回声增粗，肝内可见数个低回声结节，最大者约 0.8cm；胆囊壁毛糙，腔内未见结石。,extracted
```

### 四态汇总（`out/summary.json`）

```json
{
  "total": 3,
  "successful": 2,
  "failed": 0,
  "skipped": 0,
  "rejected": 1,
  "success_rate": 66.67,
  "errors": {
    "外院影像报告_扫描件.pdf": "no_text_layer PDF 无文本层（仅图像，需 OCR 或人工补录）"
  }
}
```

### 终端回显

```text
外院检查报告调阅 · 跑批汇总
  输入目录      : tests/fixtures/
  文件总数      : 3
  成功 / 失败 / 跳过 / 拒判 : 2 / 0 / 0 / 1
  抽取字段行数  : 3
  耗时          : 0.001 秒
  字段表        : out/fields.csv
  汇总          : out/summary.json
  [rejected] 外院影像报告_扫描件.pdf — no_text_layer PDF 无文本层（仅图像，需 OCR 或人工补录）
```

## 概念 / 实测对照

### 视觉目标

结构化视觉目标卡见 [`docs/concepts/visual-target.md`](docs/concepts/visual-target.md)：起始态（空目录提示下一步）、首个可用瞬间（字段表首次落盘）、成形态（完整调阅包 + 拒判清单），含配色、字号阶梯与信息层级约定。本环境无图像生成能力，故**只保留结构化目标卡，不伪造概念图**。

### 实测证据

真实运行截图落在 [`docs/screenshots/`](docs/screenshots/)（主屏满数据 / 空态 / 错态 / 加载态与 1440 / 1024 / 768 三档宽度），均由实际跑批渲染采集（headless Chrome），非设计稿。

![主屏满数据（1440）](docs/screenshots/shot_main_1440.png)

![主屏 1024 宽度](docs/screenshots/shot_main_1024.png)

![主屏 768 宽度](docs/screenshots/shot_main_768.png)

![空态](docs/screenshots/shot_empty_1440.png)

![错态](docs/screenshots/shot_error_1440.png)

![加载态](docs/screenshots/shot_loading_1440.png)

> **诚实标注**：概念卡描述的是信息层级与密度意图，上面四张为真实运行渲染。二者在视觉上必然有差距，差距以实测为准。

## 架构与数据流

```
   外院报告来源
        │
        ├─ ① 正式接口 GET /api/v1/shared-reports  （Bearer）
        ├─ ② 文件投递 共享目录 + manifest.csv     （GB18030 文件名兜底）
        └─ ③ 只读视图 V_SHARED_REPORT              （只读账号）
        │
        ▼
   ┌────────────────────────────┐
   │  取数层 ingest/            │  三种形态 → 同一内部结构 ReportDocument
   │  （不猜 report_id：无清单则标 unlinked） │
   └──────────────┬─────────────┘
                  ▼
   ┌────────────────────────────┐
   │  解析层 parse/              │  内容分离 → 块区间 → 页码索引
   │  blocks / citation         │  页码缺失写 None（跳过而不是猜）
   └──────────────┬─────────────┘
                  ▼
   ┌────────────────────────────┐
   │  抽取层 extract/            │  结论段归位（只搬运外院原文）
   │  conclusion                │  歧义 → ambiguous，不出值
   └──────────────┬─────────────┘
                  ▼
   ┌────────────────────────────┐
   │  编排层 orchestrator/       │  逐文件隔离 + 四态汇总
   │  batch                     │  成功 / 失败 / 跳过 / 拒判
   └──────────────┬─────────────┘
                  ▼
        out/fields.csv   out/调阅包.md   out/summary.json   （确认后 submit 幂等回写）
```

### 关键不变量

- **出处不完整就不出值**：字段必须带齐 `file` / `page` / `block_id` / `snippet` 四项，缺一不落盘。
- **歧义不产猜测**：候选块不唯一即判 `ambiguous`，保留候选出处但不出值，与「页码拿不到就跳过而不是猜」同一口径。
- **失败不静默改数据**：解析异常、拒判都只改状态与原因码，不改已抽出的值，也不改任何平台侧状态。
- **单份失败不拖垮整批**：每份文件独立 try/except，四态计数与实际产出逐项一致。
- **不猜平台关联**：没有关联清单时 `report_id` 标 `unlinked`，不回写、不编造编号。

## 安全与合规边界

- 只整理**外院报告上已经写着的**文字，不生成诊断、不给治疗建议、不改写结论措辞；本院能否免做某项检查由医生判断。
- 产物与回写载荷只保留 `report_id`、块 id、页码与原文片段；解析前脱敏遮蔽层把可识别明细替换为占位符，患者关联由平台按 report_id 反查。
- 不直连 HIS / 电子病历 / 医保结算，不写入任何临床状态；本产品是调阅与核对工具，不是医嘱系统。

## 验收与自检

| 验收项 | 命令 | 期望结果 |
|--------|------|----------|
| 跑批验收 | `bash scripts/verify_e2e.sh` | 退出码 0，逐步打印 12 项校验结果 |
| 字段带出处 | `cut -d, -f6-9 out/fields.csv` | 每行的文件、页码、块 id、片段均非空 |
| 四态汇总 | `python3 -c "import json;print(json.load(open('out/summary.json'))['rejected'])"` | 拒判数为 1（无文本层扫描件） |
| 扫描件拒判 | `python3 -m pytest -q tests/test_vertical_slice.py` | 3 passed |
| 脏样本可重生成 | `python3 scripts/make_fixtures.py` | 退出码 0，无文本层 PDF 与 GB18030 内容样本重建成功 |
| 关注区块完整 | `grep -q '## 关注我们' README.md && test -f qrcode.jpg` | 均通过 |

## 项目结构

```
cross-hospital-report-lookup/
├── README.md                       # 产品说明（面向信息科 / 医生 / 医保办）
├── pyproject.toml                  # 打包与测试配置（src 布局、可编辑安装）
├── requirements.txt                # 运行期依赖清单（标准库实现，注明原因）
├── .gitignore                      # 排除运行时产物与缓存，不排除 qrcode.jpg
├── qrcode.jpg                      # 公众号二维码（README 关注区块引用）
├── assets/
│   └── tokens.css                  # 导出包设计令牌真源（色彩 / 字号 / 间距 / 圆角 / 阴影 / 动效 / 焦点环）
├── design-system/
│   └── default/                    # 设计系统生成器留档（MASTER.md / tokens 指针，真源仍是 assets/tokens.css）
├── docs/
│   ├── DESIGN.md                   # 令牌取值表、改写记录、七态与表格规范（视觉地基）
│   ├── concepts/
│   │   └── visual-target.md        # 结构化视觉目标卡（无图像能力，不伪造图）
│   └── screenshots/                # 真实运行截图（headless Chrome + 终端回显）
├── reports/                        # 指标与回归报告落点（gold-matrix.md 等）
├── scripts/
│   ├── make_fixtures.py            # 生成脏样本：无文本层 PDF + GB18030 内容/文件名
│   └── verify_e2e.sh               # 端到端验收脚本（安装→跑批→校验→幂等）
├── src/report_lookup/
│   ├── __main__.py                 # python -m report_lookup 入口
│   ├── cli.py                      # CLI：run 子命令、产物落盘、终端回显
│   ├── models.py                   # 领域模型：ReportDocument / Field / Citation / Rejected
│   ├── parse/
│   │   ├── blocks.py               # 内容分离 → 块区间 → 页码索引（页码缺失写 None）
│   │   ├── citation.py             # 字段级出处下沉 + 歧义不产猜测
│   │   └── pdf_probe.py            # PDF 文本层粗探（无文本层即拒判）
│   ├── extract/
│   │   └── conclusion.py           # 结论段归位（只搬运外院原文）
│   ├── ingest/
│   │   └── dir_adapter.py          # 目录投递形态：编码兜底、sha256 指纹、不猜 report_id
│   └── orchestrator/
│       └── batch.py                # 逐文件隔离 + 四态汇总
└── tests/
    ├── fixtures/                   # 真实形态样本（含脏数据变体）
    ├── gold/                       # 金标准夹具（人工标注脱敏样例，96 例）
    ├── stress/                     # 压力集（生成器产物，不参与通过判定）
    ├── test_vertical_slice.py      # 端到端竖切验收用例
    └── test_verify_*.py            # 判定内核 / 出处链 / 适配 / 回写验收用例
```

## License

MIT

---

## 关注我们

欢迎扫码关注公众号，获取项目更新与交流加群：

![关注我们](qrcode.jpg)