# coffee-dashboard

虚构咖啡店的演示项目，用来测试「AI 用微软官方 Power BI 报表 skill 搭看板」。只放示例数据，不放任何工作文件。

## 数据源
- 默认从 GitHub 上 powerbi-kit 的示例数据网址读 CSV（参数「数据源」）。
- 打不开 GitHub 时：Power Query → 管理参数，把「数据源」改成本仓库 `coffee-dashboard\data` 的完整路径（例如 `D:\powerbi-projects\coffee-dashboard\data`），再刷新。

## 刷新方式
Desktop 打开 `Coffee.pbip` → 主页 → 刷新。仓库里不存缓存，第一次打开没有数据，刷新一次就有。

## 模型和口径
- 表：销售明细（一天 × 一店 × 一产品）、门店（6 家）、产品（10 个，4 个品类）、目标（2025 年各店目标）、日期（2024–2025，DAX 计算表）
- 度量值：总销售额、总杯数、2025 销售额、2024 销售额、同比增长、杯均价（合计相除）、目标总额、完成率（2025 销售额 ÷ 目标）
- 对账：2025 销售额 2,152,694；2024 销售额 2,048,282；2025 杯数 103,369；机场店完成率 93.2%

## 负责人
NeoSun。模型和报表文件由 AI 按微软 skills-for-fabric 的 semantic-model-authoring / powerbi-report-cli 规则生成，用 powerbi-report-author 0.5.0 校验。
