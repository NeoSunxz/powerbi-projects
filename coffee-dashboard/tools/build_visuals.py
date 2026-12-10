"""按 powerbi-report-cli skill 的模板，给「2025 年经营看板」页生成视觉对象（PBIR visual.json）。
用法：python3 coffee-dashboard/tools/build_visuals.py，然后 powerbi-report-author validate coffee-dashboard/Coffee.Report"""
import hashlib, json, pathlib
PAGE = pathlib.Path(__file__).resolve().parents[1] / "Coffee.Report/definition/pages/1b091e3d374b4308bdeb"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}

def measure(t, m):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}, "queryRef": f"{t}.{m}", "nativeQueryRef": m}

def column(t, c):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}

def visual(key, vtype, pos, roles, title=None, objects=None):
    name = hashlib.md5(key.encode()).hexdigest()[:20]
    x, y, w, h = pos
    vc = {}
    if title:
        vc["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]
    body = {"$schema": SCHEMA, "name": name,
            "position": {"x": x, "y": y, "z": 1000, "height": h, "width": w, "tabOrder": 1000},
            "visual": {"visualType": vtype, "query": {"queryState": {r: {"projections": p} for r, p in roles.items()}}}}
    if objects:
        body["visual"]["objects"] = objects
    if vc:
        body["visual"]["visualContainerObjects"] = vc
    d = PAGE / "visuals" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "visual.json").write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# 上：三个关键数（一张多值卡片）+ 门店切片器
visual("kpi", "cardVisual", (16, 16, 1000, 120), {"Data": [measure("销售明细", "2025 销售额"), measure("销售明细", "同比增长"), measure("目标", "完成率")]},
       objects={"value": [{"properties": {"fontSize": lit("28D")}, "selector": {"id": "default"}}],
                "label": [{"properties": {"fontSize": lit("12D")}, "selector": {"id": "default"}}]})
visual("slicer-store", "slicer", (1032, 16, 232, 120), {"Values": [column("门店", "门店")]},
       objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                "header": [{"properties": {"show": lit("true"), "text": lit("'门店'")}}]})
# 中：每月走势 + 各门店完成率
visual("trend", "lineChart", (16, 152, 624, 272), {"Category": [column("日期", "月份")], "Y": [measure("销售明细", "2025 销售额")]},
       title="2025 年每月销售额")
visual("store-rate", "clusteredBarChart", (656, 152, 608, 272), {"Category": [column("门店", "门店")], "Y": [measure("目标", "完成率")]},
       title="各门店目标完成率")
# 下：品类占比 + 产品排行
visual("category", "donutChart", (16, 440, 624, 264), {"Category": [column("产品", "品类")], "Y": [measure("销售明细", "2025 销售额")]},
       title="2025 年各品类销售额占比")
visual("product", "clusteredBarChart", (656, 440, 608, 264), {"Category": [column("产品", "产品")], "Y": [measure("销售明细", "2025 销售额")]},
       title="2025 年各产品销售额")
print("ok", len(list((PAGE / "visuals").iterdir())))
