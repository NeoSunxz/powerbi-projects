# 咖啡店组件测试数据集

使用 `powerbi-kit` 中的虚构咖啡店样例构建，来源快照为 `7e1f70d9f1a6bbfc61338b31bcab6618473cfcca`。数据覆盖 2024–2025 年，完全用于测试。

## 打开与刷新

1. 用支持 PBIP/TMDL 的 Power BI Desktop 打开 `CoffeeKitDesign.pbip` 查看设计版报表。`CoffeeKitTest.pbip` 保留原测试报表；两者共用 `CoffeeKitTest.SemanticModel`。按需启用 Power BI 项目预览功能并重启。
2. 在“转换数据 → 管理参数”检查 `SourceFolder`。默认是 `C:/Users/Neo/AI_Project/powerbi-projects/coffee-kit-test/data`；移动项目后改为实际的 `data` 文件夹绝对路径。
3. 执行“刷新”。首次访问本地文件时，按 Desktop 提示配置数据源隐私级别。
4. 在 DAX 查询视图运行本项目 `tests/check_coffee_model.dax`。14 行检查的“通过”列应全部为 True；运行前清除外部筛选。

六个原始 `.pbiviz` 包位于 `components/`（含 milestones 时间轴 timeline-chart），四套主题位于 `themes/`。设计版已嵌入这六个组件并绑定字段，没有修改组件源码或重新打包。模型已经刷新时通常无需再次刷新；若打开后没有数据，再执行上述刷新步骤。

## 设计版报表

`CoffeeKitDesign.Report/` 包含三页，使用燕麦拿铁配色与 1440 × 1100 画布；前两页固定为 2025 年，第三页时间轴跨 2024–2025：

- **01 经营概览**：销售额、杯数、年度完成率和同比指标；每日销售日历热力图、门店年度目标子弹图、产品贡献帕累托图；提供区域和门店筛选器。
- **02 产品表现**：销售额、杯数、平均杯价和营业门店数；产品月度排名变化图、产品图片卡片；提供品类和门店筛选器。
- **03 大事记**：里程碑时间轴（timeline-chart），列出 14 件虚构咖啡店大事；提供年份和类别筛选器。

概览页的日历和产品选择不会改变年度 KPI 与门店目标图，以保护年度目标口径。产品页的排名图与图片卡片互相筛选。图片卡片支持滚动浏览其余产品。

设计版另存为独立报表入口，是因为写入原报告定义时遇到权限拒绝。原报表定义保留，模型继续共用。重建脚本为 `design_report.py`，原报表备份路径和组件 SHA-256 记录在 `validation/report-design-manifest.json`。

从项目根目录检查报表结构：

```powershell
powerbi-report-author validate 'CoffeeKitDesign.Report'
```

当前结构验证为 **0 错误、0 警告**，结果见 `validation/report-design-validation.json`。此结果不代表视觉效果或交互验收；真实 Desktop 渲染截图仍待验证。

## 模型结构

| 表 | 粒度与用途 |
|---|---|
| 销售明细 | 日期 × 门店 × 产品，38,680 行；金额单位为人民币元 |
| 门店 | 6 家门店，含区域和门店类型 |
| 产品 | 10 种产品；合并 `产品图片.csv`，图片列分类为 Image URL |
| 日期 | 连续 731 天，含年、季度、月份、年月和星期序号；已标记日期表 |
| 目标 | 门店 × 年份，仅有 2025 年的 6 行年度目标 |

四条关系均为启用的一对多、维度向事实表单向筛选：日期→销售、门店→销售、产品→销售、门店→目标。保留源文件的文本键。月份名称按月份序号排序，自动日期表关闭，指标使用显式度量。

年度目标通过 `TREATAS` 接收日期年份筛选。只在单一年份、没有产品筛选且没有年以下日期属性筛选时显示，避免把年度目标误当作月度或产品目标。2024 年没有目标，返回空白。同比在上年空白或为零时返回空白。产品销售占比移除整个产品维度筛选，保留门店和日期上下文。

## 组件绑定示例

| 包 | 字段绑定 |
|---|---|
| calendar-heatmap | date=`日期[日期]`；value=`[总销售额]`，使用日期原值 |
| bullet-chart | category=`门店[门店]`；actual=`[总销售额]`；target=`[年度目标销售额]`；年份单选 2025 |
| pareto-chart | category=`产品[产品]`；value=`[总销售额]` |
| bump-chart | series=`产品[产品]`；time=`日期[年月]`；value=`[总销售额]` |
| image-cards | category=`产品[产品]`；image=`产品[图片]`；subtitle=`产品[品类]`；value=`[总销售额]`；value2=`[总杯数]` |

## 测试与基线

校验脚本已随项目携带，从项目根目录运行 `python tests/check_coffee_source.py`，只需 `jsonschema`（当前为 4.17.3），其余依赖全部为标准库。结果写入 `validation/source-results.json`；53 项检查覆盖 CSV 粒度、空值、关系键、图片内容、价格对账、汇总金额、PBIP/PBIR JSON Schema、MCP 元数据、组件包完整性和 `data/` 与源快照的一致性。

`data/` 的原始快照没有随项目携带，改为在 `validation/source-hashes.json` 记录快照提交 `7e1f70d…` 与六个 CSV 的 SHA-256，脚本据此校验数据未被改动。

JSON Schema 校验有两处已记录在 `schemaRelaxations` 的放宽，只针对 `$schema` 声明字段，其余结构规则保持严格：

- `.pbip` / `.pbism` / `.pbir` 不写 `$schema`。Power BI Desktop 保存时就是不写，而微软发布的 schema 把它列为必填，故按可选处理。
- `report.json` 的 `$schema` 只校验 3.x 主版本号。项目内 vendored schema 锁在 3.1.0，Desktop 重存后已升级到 3.3.0。

| 校验项 | 预期 |
|---|---:|
| 总销售额 | 4,200,976 |
| 总杯数 | 201,606 |
| 2024 销售额 | 2,048,282 |
| 2025 销售额 | 2,152,694 |
| 2025 年目标 | 2,180,000 |
| 2025 年完成率 | 98.747431% |

已通过 Microsoft Modeling MCP 创建、导出并重新载入 TMDL。2026-11-10 用户在 Desktop 刷新后，MCP 成功连接运行中的 CoffeeKitTest 模型，14 项 DAX 校验全部通过，查询工具报告耗时 202 ms。覆盖记录数、销售额、杯数、年度目标与完成率、日期天数、年末累计、产品占比及空值边界；完整结果保存在 `validation/live-dax-results.json`。本次验证读取已刷新数据，未再次触发刷新。`CoffeeKitTest.bim` 是模型备份，`validation/model-inspection.json` 保存此前离线 MCP 检查记录。设计版已完成页面和字段绑定，真实宿主渲染与交互仍待验收。未发布到云端。
