# 实测截图（真实运行渲染，非设计稿）

| 文件 | 内容 | 采集方式 |
|---|---|---|
| `shot_main_1440.png` | 主屏满数据（批次头 + 四态分布条 + 字段表 + 出处锚点） | headless Chrome，1440×900 |
| `shot_main_1024.png` | 主屏 1024 宽度（内边距收紧） | headless Chrome，1024×800 |
| `shot_main_768.png` | 主屏 768 宽度（单位/参考区间并入值列） | headless Chrome，768×900 |
| `shot_empty_1440.png` | 空态（零字段 + 下一步动作文案） | headless Chrome，1440×900 |
| `shot_error_1440.png` | 错态（错误码 + 处理建议） | headless Chrome，1440×900 |
| `shot_loading_1440.png` | 加载态（骨架屏 + 文案） | headless Chrome，1440×900 |
| `terminal_run.txt` | 真实终端会话：跑批四态汇总与产物落盘回显 | `python -m report_lookup run --input tests/fixtures --out out/` 标准输出 |

> 概念目标见 `docs/concepts/visual-target.md`；本目录为金标准回归全绿后的真实运行采集。
> 390 宽度降级为纵向卡片：Chrome 无头窗口宽度下限 500px，改用 390px iframe 承载实截（见 docs/DESIGN.md §7.2）。
