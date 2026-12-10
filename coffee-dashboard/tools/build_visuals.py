"""按 powerbi-report-cli skill 的模板，给「2025 年经营看板」页（1920×1080）生成视觉对象（PBIR visual.json）。
用法：python3 coffee-dashboard/tools/build_visuals.py，然后 powerbi-report-author validate coffee-dashboard/Coffee.Report
配色来自报表主题（powerbi-kit 燕麦拿铁，挂在 StaticResources/RegisteredResources），这里不写死颜色。"""
import hashlib, json, pathlib, shutil
PAGE = pathlib.Path(__file__).resolve().parents[1] / "Coffee.Report/definition/pages/1b091e3d374b4308bdeb"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
S, D = "销售明细", "目标"

def measure(t, m):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}, "queryRef": f"{t}.{m}", "nativeQueryRef": m}

def column(t, c):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}

def visual(key, vtype, pos, roles, title=None, objects=None, sort=None):
    name = hashlib.md5(key.encode()).hexdigest()[:20]
    x, y, w, h = pos
    body = {"$schema": SCHEMA, "name": name,
            "position": {"x": x, "y": y, "z": 1000, "height": h, "width": w, "tabOrder": 1000},
            "visual": {"visualType": vtype, "query": {"queryState": {r: {"projections": p} for r, p in roles.items()}}}}
    if sort:  # 按度量值从大到小排
        body["visual"]["query"]["sortDefinition"] = {"sort": [{"field": sort["field"], "direction": "Descending"}], "isDefaultSort": True}
    if objects:
        body["visual"]["objects"] = objects
    if title:
        body["visual"]["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'"), "fontSize": lit("16D")}}]}
    d = PAGE / "visuals" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "visual.json").write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

shutil.rmtree(PAGE / "visuals", ignore_errors=True)
G = 16  # 间距
# 自己的组件（powerbi-kit，私有 .pbiviz 解包在 CustomVisuals/，report.json 里登记）
BULLET = "bulletChartC2F42D2940444270A9C92188FCA9099A"
PARETO = "paretoChart813ED81E08E042B89F080945475ACCF5"
BUMP = "bumpChart38833653EEAE46F99CD49891ADEC284A"

# 第 1 行：5 个关键数（一张多值卡片）；区域、门店两个下拉框上下叠成一条窄列，不占整块
visual("kpi", "cardVisual", (G, G, 1640, 168),
       {"Data": [measure(S, "2025 销售额"), measure(S, "同比增长"), measure(D, "完成率"), measure(S, "2025 杯数"), measure(S, "2025 杯均价")]},
       objects={"value": [{"properties": {"fontSize": lit("40D"), "labelDisplayUnits": lit("1D")}, "selector": {"id": "default"}}],
                "label": [{"properties": {"fontSize": lit("16D")}, "selector": {"id": "default"}}]})
for i, (key, col) in enumerate([("slicer-region", "区域"), ("slicer-store", "门店")]):
    visual(key, "slicer", (1672, G + i * 88, 232, 80), {"Values": [column("门店", col)]},
           objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                    "header": [{"properties": {"show": lit("true"), "text": lit(f"'{col}'")}}]})
# 第 2 行：今年和去年每月对比 + 2025 年每月产品排名（排名变化图；用户觉得日历热力图没必要，换掉）
visual("trend", "lineChart", (G, 200, 936, 424), {"Category": [column("日期", "月份")], "Y": [measure(S, "2025 销售额"), measure(S, "2024 销售额")]},
       title="每月销售额：2025 和 2024")
visual("bump", BUMP, (968, 200, 936, 424), {"series": [column("产品", "产品")], "time": [column("日期", "月份")], "value": [measure(S, "2025 销售额")]},
       title="2025 年各产品每月排名")
# 第 3 行：门店实际 vs 目标（子弹图）+ 门店明细表 + 产品二八（帕累托图）
visual("store-bullet", BULLET, (G, 640, 540, 424), {"category": [column("门店", "门店")], "actual": [measure(S, "2025 销售额")], "target": [measure(D, "目标总额")]},
       title="各门店 2025 实际 vs 目标")
visual("store-table", "tableEx", (572, 640, 800, 424),
       {"Values": [column("门店", "门店"), column("门店", "区域"), column("门店", "门店类型"), measure(S, "2025 销售额"), measure(D, "目标总额"), measure(D, "完成率"), measure(S, "同比增长")]},
       title="门店明细", sort=measure(S, "2025 销售额"),
       objects={"grid": [{"properties": {"textSize": lit("15D"), "rowPadding": lit("6D")}}],  # 用户 Desktop 实测：18 号字 + 12 行距会折行
                "values": [{"properties": {"wordWrap": lit("false")}}],
                "columnHeaders": [{"properties": {"wordWrap": lit("false")}}]})
visual("product-pareto", PARETO, (1388, 640, 516, 424), {"category": [column("产品", "产品")], "value": [measure(S, "2025 销售额")]},
       title="2025 年产品二八分析")
print("ok", len(list((PAGE / "visuals").iterdir())))
