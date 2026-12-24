# signal-coffee

咖啡店 2025 经营看板（深蓝鎏金主题），4 页，给小红书主题分享做下载案例。数据是虚构的。

| 页 | 看什么 |
|---|---|
| 经营总览 | 5 个关键数、每天销售、品类、每月对比、门店 |
| 门店达标 | 实际对目标、两年变化、门店明细、区域 |
| 产品排名 | 帕累托、每月名次、带图片的产品图鉴 |
| 增长来源 | 比去年多卖的钱按门店、产品、月份拆 |

- **数据源**：示例数据压缩后存在模型里（查询「内嵌数据」），刷新不联网。第一次打开 `.pbip` 要点一次刷新；`.pbix` 打开就有数据。
- **主题**：`powerbi-kit/themes/navy-gold.json`。图上没有写死颜色和字体，导入别的主题会整份一起换。配色改自 [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates) 的 Signal 模板（MIT，Zara Zhang），许可见 `navy-gold.LICENSE.txt`。
- **自定义组件**：日历热力图、子弹图、哑铃图、帕累托图、排名变化图、图片卡片墙，都来自 powerbi-kit。
- **对账**：2025 销售额 2,152,694；2024 销售额 2,048,282；增长额 104,412；2025 杯数 103,369；完成率 98.7%。
- 报表由 `tools/build_report.py` 生成；在 Desktop 里改过以后，以 Desktop 保存的为准，别再跑脚本。
