# powerbi-projects

NeoSun 的 Power BI 示例看板，免费下载，拿去看、拿去改都行。

数据全部是虚构的咖啡店（6 家门店、10 款产品、2024–2025 年），不含任何真实业务数据。

![咖啡店 2025 经营总览](signal-coffee/images/overview.png)

## 下载

**[点这里下载全部文件（zip）](https://github.com/NeoSunxz/powerbi-projects/archive/refs/heads/main.zip)**，解压后按下面的表找到要看的看板。

只想要配色主题：在 powerbi-kit 里，打开 [navy-gold.json（深蓝鎏金）](https://github.com/NeoSunxz/powerbi-kit/blob/main/themes/navy-gold.json)，点右上角的下载按钮。

## 有哪些看板

| 文件夹 | 打开哪个文件 | 内容 |
|---|---|---|
| [signal-coffee](signal-coffee/) | `SignalCoffee.pbip` | **推荐先看这个。** 深蓝鎏金主题，4 页：经营总览、门店达标、产品排名、增长来源。数据存在文件里，刷新不用联网 |
| [coffee-dashboard](coffee-dashboard/) | `Coffee.pbip` | 燕麦拿铁主题，1 页经营看板；`Waterfall.pbip` 是瀑布图的例子。刷新时从 GitHub 读数据 |
| [coffee-kit-test](coffee-kit-test/) | `CoffeeKitDesign.pbip` | 自定义组件的测试报表，3 页。刷新前要先改数据文件夹路径，看文件夹里的说明 |

## 怎么打开

1. 把 Power BI Desktop 更新到最新版。
2. 解压 zip，进到看板文件夹，双击 `.pbip` 文件。旁边的 `.Report` 和 `.SemanticModel` 文件夹要留在原处，少了打不开。
3. 点「主页 → 刷新」。第一次打开是没有数据的，刷新一次就有。

## 把深蓝鎏金用到自己的报表上

1. 打开自己的报表，点「设计 → 导入主题」，选下载好的 `navy-gold.json`。
2. 有的图没变色，多半是以前手动改过颜色：选中它，在格式面板里重置为默认值。

## 常见问题

- **图显示不出来**：日历热力图、子弹图、图片卡片这些是自定义组件，没有经过微软认证，公司电脑可能会禁用。只用主题文件不受影响。
- **解压时提示路径太长**：换一个浅一点的位置，比如直接解压到 `D:\`。
- **想单独要某个主题、组件或示例数据**：在 [powerbi-kit](https://github.com/NeoSunxz/powerbi-kit)。

## 来源

深蓝鎏金的配色改自 Zara Zhang 的 [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates) 里的 Signal 模板（MIT 许可），许可原文在 [navy-gold.LICENSE.txt](signal-coffee/navy-gold.LICENSE.txt)。
