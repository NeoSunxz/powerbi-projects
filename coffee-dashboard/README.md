# coffee-dashboard

虚构咖啡店的演示项目，用来测试「AI 用微软官方 Power BI 报表 skill 搭看板」。只放示例数据，不放任何工作文件。

## 数据源
- 默认从 GitHub 上 powerbi-kit 的示例数据网址读 CSV（参数「数据源」）。
- 打不开 GitHub 时：Power Query → 管理参数，把「数据源」改成本仓库 `coffee-dashboard\data` 的完整路径（例如 `D:\powerbi-projects\coffee-dashboard\data`），再刷新。

## 刷新方式
Desktop 打开 `Coffee.pbip` → 主页 → 刷新。仓库里不存缓存，第一次打开没有数据，刷新一次就有。

## 模型和口径
- 表：销售明细（一天 × 一店 × 一产品）、门店（6 家）、产品（10 个，4 个品类）、目标（2025 年各店目标）、日期（2024–2025，DAX 计算表）
- 度量值：总销售额、总杯数、2025 销售额、2024 销售额、2025 杯数、2025 杯均价、同比增长、杯均价（合计相除）、目标总额、完成率（2025 销售额 ÷ 目标）
- 对账：2025 销售额 2,152,694；2024 销售额 2,048,282；2025 杯数 103,369；完成率（6 家合计）98.7%；机场店 93.2%

## 报表
- 一页「2025 年经营看板」，画布 1920×1080，主题用 powerbi-kit 的燕麦拿铁（`StaticResources/RegisteredResources/oat-latte-3f9a2c.json`）。
- 8 个视觉对象：5 个关键数的多值卡片、区域和门店下拉切片器（叠成一列）、每月 2025 vs 2024 折线、门店明细表；另外 3 个用 powerbi-kit 自己的组件：排名变化图（2025 各产品每月排名）、子弹图（门店实际 vs 目标）、帕累托图（产品二八）。
- 自定义组件：`.pbiviz` 解包在 `Coffee.Report/CustomVisuals/<GUID>/`，在 report.json 的 resourcePackages 里登记（type CustomVisual）。组件更新后要重新解包。
- **改了组件或拉了新版本后，要把 Desktop 完全关掉再打开**：自定义组件只在打开文件时加载，点「应用外部更改」不会加载，会报 CustomVisualNotFound（2026-12-10 实测）。
- 视觉对象由 `tools/build_visuals.py` 生成；在 Desktop 里手动改过的话，以 Desktop 保存的文件为准，别再跑脚本覆盖。

## 负责人
NeoSun。模型和报表文件由 AI 按微软 skills-for-fabric 的 semantic-model-authoring / powerbi-report-cli 规则生成，用 powerbi-report-author 0.5.0 校验。
