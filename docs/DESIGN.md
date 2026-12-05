# 设计系统 · 外院检查报告调阅（导出包视觉地基）

> 本文件定义**导出包**（自包含静态 HTML）的视觉地基。硬约束：`uis/UI_BASELINE.md`（冲突时以基线为准）。
> **令牌真源**：`assets/tokens.css`——导出包内联此文件；代码里除 `0` / `1px` / `100%` 外不得出现裸值。
> 机检：`python3 cf_ui_ref.py --audit cross-hospital-report-lookup`（error 必须为 0）。

## 0. 形态与取舍

| 项 | 取值 | 理由 |
|----|------|------|
| 渲染栈 | 纯 CLI + 导出包（静态 HTML / CSV / Markdown） | 管理员在院内 Linux 主机跑批，医生取导出包；不需要常驻服务面与鉴权面 |
| 组件方案 | 原生 HTML + 自建令牌层，不引 UI 框架、不引图表库 | 重型框架的默认皮肤是「像 demo」的主要来源；导出包要能单文件离线分发 |
| 视觉主角 | **四态分布条**（管理员第一眼问的是「有没有要人补录的」） | 一屏一个主角；字段表是第二主角，拒判清单在其后 |
| 色彩基调 | 浅色为主，不做深色模式 | 导出包面向院内白天与打印场景；深色模式须走独立令牌，首版不做以免留暗色半成品 |
| 动效档位 | 四档齐备，但**只启用 120ms 与 180ms 两处** | 导出包无路由、无面板进出；动效多于三处即装饰 |

---

## 1. 令牌取值表

### 1.1 色彩

**中性层**（先建中性层，再叠主色）

| 令牌 | 值 | 用途 |
|------|----|------|
| `--color-bg` | `#F7F8F8` | 页面底色（比纯白柔和，长时间看不刺眼） |
| `--color-surface` | `#FFFFFF` | 卡片 / 表格底 |
| `--color-surface-subtle` | `#F1F4F5` | 表头、只读区底 |
| `--color-surface-hover` | `#F4F7F8` | 表格行悬停底 |
| `--color-surface-disabled` | `#F1F3F4` | 禁用态底 |
| `--color-border` | `#E3E7EA` | 分隔线（1px hairline） |
| `--color-border-strong` | `#C9D1D6` | 强分隔：表头下沿、输入框常态 |
| `--color-text` | `#1A1F24` | 主文字（不用纯黑） |
| `--color-text-secondary` | `#5B6670` | 次要文字：说明、时间、来源 |
| `--color-text-placeholder` | `#98A2AC` | 仅 placeholder 与禁用态 |
| `--color-text-inverse` | `#FFFFFF` | 深底上的文字 |

**主色（一组 · 深青 = 机构识别色）**

| 令牌 | 值 | 用途 |
|------|----|------|
| `--color-primary` | `#0891B2` | 基色：图标、强调边框、分布条填充、选中标尺（**不作正文色**，见 §4 对比度） |
| `--color-primary-strong` | `#0A5E72` | 主按钮底、链接文字（白字 7.3:1） |
| `--color-primary-hover` | `#0B6A80` | 主按钮悬停 |
| `--color-primary-active` | `#084E5E` | 主按钮按下 |
| `--color-primary-soft` | `#E6F4F8` | 选中行底 / 软徽标底 |
| `--color-on-primary` | `#FFFFFF` | 主色上的文字 |

**语义四色**（状态专用，不得挪作装饰）

| 语义 | 实色 | 浅底 | 场景 |
|------|------|------|------|
| success 通过 / 已闭环 | `#067647` | `#ECFDF3` | 解析成功、已确认回写 |
| warning 待确认 / 临界 | `#B54708` | `#FFFAEB` | 待人工确认、跳过的增量件 |
| danger 违规 / 失败 | `#B42318` | `#FEF3F2` | 解析失败、凭据缺失、必须处理 |
| info 提示 / 说明 | `#175CD3` | `#EFF8FF` | 说明性提示、链接 |

> **不靠颜色单独承载含义**：四态标签一律「颜色 + 文字 + 图标」三重表达（WCAG 1.4.1）。

**焦点环**：`--color-ring: #0A5E72`（较主色基色加深一档），`--ring-width: 2px`，`--ring-offset: 2px`。

### 1.2 字体与字号

| 令牌 | 值 | 用途 |
|------|----|------|
| `--font-sans` | `-apple-system, BlinkMacSystemFont, "PingFang SC", "HarmonyOS Sans SC", "Source Han Sans SC", "Microsoft YaHei", system-ui, sans-serif` | 全局；不引入需联网加载的中文字体（院内网通常出不去） |
| `--font-mono` | `ui-monospace, "SF Mono", Menlo, Consolas, monospace` | 编码列、终端表格 |
| `--text-2xs` | `0.6875rem`（11px） | 辅助标记、单位、轴标签 |
| `--text-xs` | `0.75rem`（12px） | 表头、辅助说明、标签 |
| `--text-sm` | `0.8125rem`（13px） | 表格正文、紧凑列表 |
| `--text-base` | `0.875rem`（14px） | 正文、表单、按钮（界面基数 14） |
| `--text-lg` | `1rem`（16px） | 区块标题、强调正文 |
| `--text-xl` | `1.25rem`（20px） | 页面内小节标题 |
| `--text-2xl` | `1.625rem`（26px） | 页面主标题 |
| `--text-3xl` | `2rem`（32px） | 概览数字 |

- 行高：标题 `1.25` / 正文 `1.5` / 表格 `1.35` / 数字卡片 `1.1`；字重只用 `400 / 500 / 600`。
- **字号一律 rem**（尊重浏览器字号偏好），正文不小于 12px（表头允许 12）。

### 1.3 间距、圆角、阴影、动效、布局

| 令牌 | 值 | 令牌 | 值 |
|------|----|------|----|
| `--space-1` | `4px` | `--radius-sm` | `4px` |
| `--space-2` | `8px` | `--radius-md` | `6px` |
| `--space-3` | `12px` | `--radius-lg` | `10px` |
| `--space-4` | `16px` | `--radius-badge` | `3px` |
| `--space-5` | `20px` | `--shadow-1` | `0 1px 2px rgba(26,31,36,.06)` |
| `--space-6` | `24px` | `--shadow-2` | `0 4px 12px rgba(26,31,36,.10)` |
| `--space-8` | `32px` | `--shadow-3` | `0 12px 32px rgba(26,31,36,.16)` |
| `--space-10` | `40px` | `--dur-1 / 2 / 3 / 4` | `120 / 180 / 240 / 320ms` |

- 缓动：入场 `--ease-enter: cubic-bezier(.2,.8,.2,1)`，出场 `--ease-exit: cubic-bezier(.4,0,1,1)`，位移 `--ease-inout: ease-in-out`；位移幅度 ≤ 24px。
- 阴影**只三级**：卡片 / 浮层 / 模态。
- 布局：`--page-max-width: 1280px` 居中；`--page-padding: 24px`。
- 表格尺寸：`--table-head-height: 40px`、`--table-row-height: 36px`（紧凑 32 / 可点击 44）、`--table-page-size: 100`（> 200 行分页）。
- 动效别名：`--motion-fast/base/slow/slower` = `--dur-1..4`（Phase 2 选型文档的暂定命名，取值一致）。

---

## 2. 改写记录（生成器通用产物 → 基线取值）

`python3 cf_ui_ref.py --design-system -p "外院检查报告调阅" --query "cross hospital report lookup evidence export audit" --stack web --out cross-hospital-report-lookup` 的原始产物为通用调色板（深浅混搭、Outfit / Work Sans 西文无衬线、缺 radius / shadow / duration / ring 四组令牌）。按 `uis/UI_BASELINE.md` 逐项改写：

| 项 | 生成器通用值 | 本项目取值 | 理由 |
|----|------------|----------|------|
| 页面底 | `#F8FAFC` | `#F7F8F8` | 基线指定的中性底（冷白改中性灰） |
| 正文色 | `#0F172A` | `#1A1F24` | 基线指定；不用近黑蓝 |
| 次要文字 | `#475569` | `#5B6670` | 基线指定 |
| 分隔线 | `#CBD5E1` | `#E3E7EA` | 1px hairline，基线指定 |
| 主色 | `#1E3A5F`（trust navy） | `#0891B2` 基色 + `#0A5E72` 深色一档 | 深青 = 机构识别色方向；深色一档承载主按钮与链接文字，保证白字 ≥ 4.5:1 |
| 强调色 | `#16A34A`（signature green） | 删除 | 绿色只以 success 语义出现，不另设装饰色 |
| 破坏色 | `#DC2626` | `#B42318` | 换成基线 danger 语义色，失败/违规统一 |
| 语义色 | 仅 destructive | success / warning / danger / info 四色齐全 | 基线要求语义四色齐备 |
| 字体 | Outfit + Work Sans（Google Fonts 外链） | 中文系统栈 + 等宽栈 | 院内网通常出不去；外链字体是「像 demo」的来源 |
| 字号 | 未产出 | 11/12/13/14/16/20/26/32（rem） | 基线字号阶梯，界面基数 14 |
| 间距 | 4/8/16/24/32/48/64 | 4/8/12/16/20/24/32/40（4 基数，8 主格） | 基线栅格 |
| radius | 未产出 | 4 / 6 / 10（+ 徽标 3） | 基线要求补齐 |
| shadow | 4 级（含 xl） | 3 级（卡片 / 浮层 / 模态） | 基线禁止超过三级 |
| duration | 未产出 | 120 / 180 / 240 / 320ms 四档 | 基线动效四档 |
| ring | `#1E3A5F`（= 主色） | `#0A5E72`（与主色基色不同） | 基线要求焦点环与主色不同或加深一档 |
| 渐变 / 玻璃拟态 | 生成器建议 | 一律不用 | 基线禁止 |

> 生成器原始产物留在 `design-system/default/`（MASTER.md 为生成器留档，`tokens.css` 已替换为指向真源的说明，见该文件头部）。

---

## 3. 组件状态（七态齐备）

每个可交互元素都要有：**默认 / 悬停 / 按下 / 焦点可见 / 禁用 / 加载 / 空与错**。少一态视为未完成。

### 3.1 按钮（高度 36px，圆角 `--radius-md`，每屏主按钮至多一个）

| 状态 | 表现 | 令牌 |
|------|------|------|
| 默认 | 深青底 + 白字 | bg `--color-primary-strong` / color `--color-on-primary` |
| 悬停 | 底色加深一档，`--dur-2` 过渡 | bg `--color-primary-hover` |
| 按下 | 位移 1px 且阴影收紧 | `transform: translateY(1px)` + `--shadow-1` |
| 焦点可见 | 2px 焦点环 + 2px 偏移 | `outline: var(--ring-width) solid var(--color-ring)` |
| 禁用 | 灰底 + 占位文字 + 禁止指针 | bg `--color-surface-disabled` / color `--color-text-placeholder` |
| 加载 | 旋转指示器 + 文案「处理中…」 | `animation-duration: var(--dur-3)`；超过 400ms 必须有反馈 |
| 空 / 错 | 见 §3.5 | — |

### 3.2 输入框（label 常驻在上方，错误提示就近在下方写清「错在哪、怎么改」）

| 状态 | 表现 | 令牌 |
|------|------|------|
| 默认 | 1px 边框 | border `--color-border-strong` |
| 悬停 | 边框加深 | border `--color-text-placeholder` |
| 聚焦 | 主色边框 + 焦点环 | border `--color-primary` + ring |
| 错误 | 危险色边框 + 下方具体提示 | border `--color-danger` / color `--color-danger` |
| 禁用 | 灰底 + 占位文字 | bg `--color-surface-disabled` |
| 加载 | 右内嵌 spinner | — |

### 3.3 表格行（本产品的主界面）

| 状态 | 表现 |
|------|------|
| 默认 | 白底，36px 行高 |
| 悬停 | 浅灰底 `--color-surface-hover`，仅 `background-color` 过渡 120ms |
| 选中 | 浅青底 `--color-primary-soft` + 左侧 3px 主色标尺 |
| 焦点可见 | 行内 `outline: 2px solid var(--color-ring)`（inset，避免被相邻行裁切） |
| 禁用 | 灰底 + 占位文字 |
| 加载 | 骨架行（`--color-surface-subtle` 占位块 + 240ms 微光） |
| 空 / 错 | 见 §3.5 |

### 3.4 状态徽标（四态）

| 状态 | 徽标样式 |
|------|----------|
| 成功 | `--color-success-soft` 底 + `--color-success` 字 + 对勾 SVG |
| 待确认 | `--color-warning-soft` 底 + `--color-warning` 字 + 沙漏 SVG |
| 失败 | `--color-danger-soft` 底 + `--color-danger` 字 + 叉号 SVG |
| 拒判 / 说明 | `--color-info-soft` 底 + `--color-info` 字 + 问号 SVG |

徽标内边距 `--space-1` / `--space-2`，圆角 `--radius-badge`，**图标一律内联 SVG，禁止 emoji 当图标**。

### 3.5 空态与错态（给下一步动作，不给空白页）

| 区块 | 文案口径 | 例子 |
|------|---------|------|
| 空态（无文件） | 说清为什么空 + 下一步动作 | `inbox 目录为空 → 先让区域平台投递当日外院报告，或改用 --from-api 走接口取数` |
| 空态（无字段） | 说清是哪一步没产出 | `本批 12 份文件均无文本层 → 请对方机构补投带文本层的 PDF 或 Excel 导出` |
| 错态 | 错误码 + 降级建议 | `region_platform_token 缺失 → 设置环境变量后重跑（已解析历史结果不受影响）` |
| 错态（可重试） | 错误码 + 重试入口 | `source_unavailable → 该文件的上游下载地址已过期，请平台重新生成 file_url` |

---

## 4. 对比度抽检（WCAG 2.2）

| 前景 / 背景 | 对比度 | 判定 |
|--------------|--------|------|
| `--color-text` `#1A1F24` on `#FFFFFF` | 16.6 : 1 | ✅ 正文 ≥ 4.5:1 |
| `--color-text-secondary` `#5B6670` on `#FFFFFF` | 5.9 : 1 | ✅ 次要文字 ≥ 4.5:1 |
| `--color-text-inverse` `#FFFFFF` on `--color-primary-strong` `#0A5E72` | 7.3 : 1 | ✅ 主按钮文字 ≥ 4.5:1 |
| `#FFFFFF` on `--color-danger` `#B42318` | 6.6 : 1 | ✅ |
| `#FFFFFF` on `--color-success` `#067647` | 5.7 : 1 | ✅ |
| `#FFFFFF` on `--color-warning` `#B54708` | 5.4 : 1 | ✅ |
| `#FFFFFF` on `--color-info` `#175CD3` | 6.0 : 1 | ✅ |
| `--color-ring` `#0A5E72` on `#FFFFFF` | 7.3 : 1 | ✅ 焦点环 ≥ 3:1 |
| `--color-primary` `#0891B2` on `#FFFFFF` | 3.7 : 1 | ⚠️ 仅用于**图形**（图标、标尺、分布条 ≥ 3:1）；**不得**用作正文色 |
| `--color-text-placeholder` `#98A2AC` on `#FFFFFF` | 2.6 : 1 | ⚠️ 仅 placeholder 与禁用态（基线允许），不得承载正文信息 |

---

## 5. 表格规范

| 项 | 规定 |
|----|------|
| 表头 | `position: sticky; top: 0; z-index: var(--z-sticky)`，高 `--table-head-height`，底 `--color-border-strong` |
| 行高 | 标准 `--table-row-height`（36px）；紧凑 32px；可点击行 44px（触达 ≥ 24×24，WCAG 2.5.8） |
| 行悬停 | 底色 `--color-surface-hover`，120ms 仅过渡 `background-color` |
| 选中态 | 底色 `--color-primary-soft` + 左侧 3px `--color-primary` 标尺，与悬停态可区分 |
| 数值列 | 右对齐 + `font-variant-numeric: tabular-nums`（工具类 `.tnum`），结果值 / 单位 / 参考区间 / 页码 / 耗时 / 成功率全部适用 |
| 长文本 | 片段列截断 + `title` 悬浮全文；出处列（文件 · 页 · 块）不换行 |
| 空态 | 图标 + 说明 + 下一步动作，不给空白页 |
| 超量 | 超过 200 行分页（每页 `--table-page-size` = 100 行 + 页码导航），不一次渲染 |
| 导出 | 同一份数据并行导出 CSV（交 Excel 二次筛选），CSV 侧不做对齐处理 |

### 响应式四档

| 视口 | 形态 |
|------|------|
| 1440 | 完整表格，内容区最大宽 1280px 居中 |
| 1024 | 完整表格，页面内边距收到 `--space-5` |
| 768 | 表格保留，次要列（单位、参考区间）合并到「值」单元格的第二行 |
| 390 | **降级为纵向卡片**：每行一个字段块，字段名与出处分行堆叠，表格语义标记保留在 `data-label` |

---

## 6. 焦点与降级规格

| 项 | 规格 |
|----|------|
| 焦点环 | `outline: var(--ring-width) solid var(--color-ring); outline-offset: var(--ring-offset)`（2px + 2px） |
| 适用范围 | 链接、按钮、输入、复选、`<summary>` 详情、`[tabindex]` 元素，一律 `:focus-visible` |
| 禁止 | 不得用 `outline: none` 了事；`:focus:not(:focus-visible)` 才允许去掉环（鼠标点击不显示，键盘导航必须显示） |
| 降级 | `@media (prefers-reduced-motion: reduce)`：四个时长令牌归零，`transition-duration` / `animation-duration` 强制 0ms，只保留透明度变化 |
| 打印 | `@media print`：底色归白，hairline 保留，阴影去除 |

---

## 7. 组件层与导出包骨架（任务 3 落定）

样式分两层，职责不同：

| 层 | 文件 | 职责 | 纪律 |
|----|------|------|------|
| 令牌层 | `assets/tokens.css` | **唯一令牌真源**：色板 / 字号阶梯 / 间距栅格 / 圆角 / 阴影 / 动效时长 / 焦点环 / 降级块 | 改色板只改这里 |
| 组件层 | `assets/pack.css` | 导出包的组件样式（批次头 / 四态分布条 / 字段表 / 徽标 / 按钮 / 分页器 / 空错态 / 响应式） | 只允许 `var(--token)` 引用，**不得出现裸色值**；允许的裸值只有 `0` / `1px` / `100%` 与响应式断点 |

导出包渲染时把两层一起内联进单文件 HTML（`src/report_lookup/pack/theme.py:load_styles`），
图标走 `theme.py:ICON_PATHS` 的内联 SVG（Lucide 风格路径），**禁止 emoji 当图标**。

### 7.1 骨架阶段已落的视觉容器

| 区块 | 选择器 | 要点 |
|------|--------|------|
| 批次头 | `.batch-head` / `.batch-meta` | 机构、批次日期、待处理文件数、本批耗时；数字 `tabular-nums` |
| 四态分布条（视觉主角） | `.dist__bar` / `.dist__legend` | 段宽按计数 `flex-grow` 分配；四色 + 图标 + 文字，不靠颜色单独承载含义 |
| 字段表 | `.data-table` | 粘性表头、行悬停、选中标尺、参考区间右对齐 `tabular-nums`、片段截断挂 `title` |
| 出处两件套 | `.cite-anchor` / `.cite-file` | 「页 · 块」为主锚点常驻可见，文件名次行截断（`title` 挂全文） |
| 拒判清单 | `.reject-list` / `.error-state` | 每条带原因码与处理建议，与正常字段不混排 |
| 分页器 | `.pager` | 超过 200 行分页（每页 100 行），未超阈值一次给完 |

### 7.2 响应式四档（实测）

| 视口 | 形态 | 验证方式 |
|------|------|---------|
| 1440 | 完整表格，内容区 1280px 居中 | 无头 Chrome `--window-size=1440` 实截 |
| 1024 | 完整表格，页面内边距收窄 | 同上 |
| 768 | 表格保留，单位 / 参考区间并入「值」单元格第二行 | 同上 |
| 390 | **降级为纵向卡片**，表头语义保留在 `data-label` | Chrome 最小窗口宽 500px，用 390px 宽 iframe 承载后实截 |

> Chrome 无头模式窗口宽度下限为 500px，390 档须以 iframe 承载（`out/frame390.html`）才能真实触发断点；
> 直接 `--window-size=390` 只会得到被裁切的 500px 布局。

---

## 8. 依据

- `uis/UI_BASELINE.md`（硬约束：令牌先行、一屏一个主角、七态齐备、字号阶梯、语义四色、动效四档、验收清单）
- `uis/INDEX.md`（按场景查，不通读）
- `uis/modern-web-guidance/skills/modern-web-guidance/guides/visual-design/typography.md`（字号与行高阶梯）
- `uis/modern-web-guidance/skills/modern-web-guidance/guides/ui-components/`（表格、徽标、空态与错态的具体写法）
- `uis/ant-design/components/table/`、`uis/ant-design/DESIGN.md`（中后台表格惯例与三层令牌）
- `uis/oil-ui/references/visual-review.md`（导出包按「可核对性」评审：每行能否一眼定位到出处与状态）
- Phase 2 选型记录：round 根目录 `docs/ui-stack.md`（六项决策）
