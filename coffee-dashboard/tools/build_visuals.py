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
# 第 1 行：5 个关键数（一张多值卡片）+ 区域、门店两个切片器
visual("kpi", "cardVisual", (G, G, 1392, 168),
       {"Data": [measure(S, "2025 销售额"), measure(S, "同比增长"), measure(D, "完成率"), measure(S, "2025 杯数"), measure(S, "2025 杯均价")]},
       objects={"value": [{"properties": {"fontSize": lit("40D"), "labelDisplayUnits": lit("1D")}, "selector": {"id": "default"}}],
                "label": [{"properties": {"fontSize": lit("16D")}, "selector": {"id": "default"}}]})
for i, (key, col, text) in enumerate([("slicer-region", "区域", "区域"), ("slicer-store", "门店", "门店")]):
    visual(key, "slicer", (1424 + i * 248, G, 232, 168), {"Values": [column("门店", col)]},
           objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                    "header": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'")}}]})
# 第 2 行：今年和去年每月对比 + 各品类每月（看淡旺季）
visual("trend", "lineChart", (G, 200, 936, 424), {"Category": [column("日期", "月份")], "Y": [measure(S, "2025 销售额"), measure(S, "2024 销售额")]},
       title="每月销售额：2025 和 2024")
# 咖啡占四分之三，普通堆积柱里其他品类只剩一条细边；改成 100% 堆积，看每月的品类占比（茶饮夏天占比升高）
visual("category-month", "hundredPercentStackedColumnChart", (968, 200, 936, 424), {"Category": [column("日期", "月份")], "Series": [column("产品", "品类")], "Y": [measure(S, "2025 销售额")]},
       title="2025 年每月品类占比")
# 第 3 行：门店完成率 + 门店明细表 + 产品排行
visual("store-rate", "clusteredBarChart", (G, 640, 560, 424), {"Category": [column("门店", "门店")], "Y": [measure(D, "完成率")]},
       title="各门店目标完成率", sort=measure(D, "完成率"), objects={"labels": [{"properties": {"show": lit("true")}}]})
visual("store-table", "tableEx", (592, 640, 760, 424),
       {"Values": [column("门店", "门店"), column("门店", "区域"), column("门店", "门店类型"), measure(S, "2025 销售额"), measure(D, "目标总额"), measure(D, "完成率"), measure(S, "同比增长")]},
       title="门店明细", sort=measure(S, "2025 销售额"),
       objects={"grid": [{"properties": {"textSize": lit("15D")}}]})
visual("product", "clusteredBarChart", (1368, 640, 536, 424), {"Category": [column("产品", "产品")], "Y": [measure(S, "2025 销售额")]},
       title="2025 年各产品销售额", sort=measure(S, "2025 销售额"))
print("ok", len(list((PAGE / "visuals").iterdir())))
