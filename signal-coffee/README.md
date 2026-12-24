# 咖啡店 2025 经营看板（深蓝鎏金）

4 页示例看板，数据是虚构的。双击 `SignalCoffee.pbip` 打开，点一次「主页 → 刷新」就有数据，不用联网。

[下载全部文件（zip）](https://github.com/NeoSunxz/powerbi-projects/archive/refs/heads/main.zip) · [只要配色主题](https://github.com/NeoSunxz/powerbi-kit/blob/main/themes/navy-gold.json)

| 页 | 看什么 |
|---|---|
| 经营总览 | 5 个关键数、每天销售、品类、每月对比、门店 |
| 门店达标 | 实际对目标、两年变化、门店明细、区域 |
| 产品排名 | 少数产品的贡献、每月名次、带图片的产品图鉴 |
| 增长来源 | 比去年多卖的钱，按门店、产品、月份拆 |

![经营总览](images/overview.png)
![门店达标](images/stores.png)
![产品排名](images/products.png)
![增长来源](images/growth.png)

## 说明

- **主题**：深蓝鎏金，已经装在看板里；单独的主题文件在 powerbi-kit 的 [navy-gold.json](https://github.com/NeoSunxz/powerbi-kit/blob/main/themes/navy-gold.json)。图上没有写死颜色和字体，导入别的主题会整份一起换。
- **自定义组件**：日历热力图、子弹图、哑铃图、帕累托图、排名变化图、图片卡片墙，都来自 [powerbi-kit](https://github.com/NeoSunxz/powerbi-kit)，已经装在看板里。
- **对账**：2025 销售额 2,152,694；2024 销售额 2,048,282；增长额 104,412；2025 杯数 103,369；完成率 98.7%。
- **配色来源**：改自 Zara Zhang 的 [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates)（MIT），许可见 `navy-gold.LICENSE.txt`。
- `tools/build_report.py` 是当初生成报表的脚本，看看板用不到。
