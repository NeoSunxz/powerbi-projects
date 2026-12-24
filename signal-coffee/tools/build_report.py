"""生成「咖啡店经营看板 · 深蓝鎏金」：4 页，1920×1080。
模型用 coffee-dashboard 的，多加增长额度量值和产品图片；示例数据压缩后直接存在模型里，刷新不联网（国内连 GitHub 太慢）。
图上不写任何颜色和字体，全部跟主题走：换一个主题 JSON，整份报表一起换。

用法：python3 signal-coffee/tools/build_report.py
      powerbi-report-author validate signal-coffee/SignalCoffee.Report
在 Desktop 里手动改过以后，以 Desktop 保存的为准，别再跑这个脚本覆盖。"""
import base64
import hashlib
import json
import shutil
import uuid
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent / "coffee-dashboard"
KIT = ROOT.parents[1] / "powerbi-kit"
REPORT, MODEL = ROOT / "SignalCoffee.Report", ROOT / "SignalCoffee.SemanticModel"
THEME = "navy-gold.json"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
S, D, M, P, T = "销售明细", "目标", "门店", "产品", "日期"
G = 16  # 间距
CUSTOM = set()  # 自定义组件的 GUID：文字统一放大到 14（默认 10，在 1920 画布上偏小）


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lit(v):
    if isinstance(v, bool):
        v = str(v).lower()
    elif isinstance(v, int):
        v = f"{v}L"
    elif isinstance(v, float):
        v = f"{v:g}D"
    else:
        v = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def props(sel=None, **kw):
    e = {"properties": {k: lit(v) for k, v in kw.items()}}
    if sel:
        e["selector"] = {"id": sel}
    return [e]


def field(kind, table, name):
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
            "queryRef": f"{table}.{name}", "nativeQueryRef": name}


def col(t, c):
    return field("Column", t, c)


def mea(t, m):
    return field("Measure", t, m)


class Page:
    def __init__(self, key, name):
        self.id, self.name, self.n = hashlib.md5(key.encode()).hexdigest()[:20], name, 0

    def add(self, key, vtype, box, roles=None, title=None, sub=None, objects=None, sort=None, frame=None):
        x, y, w, h = box
        self.n += 1
        v = {"visualType": vtype}
        if roles:
            v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort["field"], "direction": "Descending"}], "isDefaultSort": True}
        if objects:
            v["objects"] = objects
        if vtype in CUSTOM:
            v["objects"] = {"text": props(fontSize=14.0), **(objects or {})}
        box_objs = dict(frame or {})
        if title:
            box_objs["title"] = props(show=True, text=title, fontSize=16.0) if "title" not in box_objs else box_objs["title"]
        if sub and "subTitle" not in box_objs:
            box_objs["subTitle"] = props(show=True, text=sub, fontSize=12.0)
        if box_objs:
            v["visualContainerObjects"] = box_objs
        name = hashlib.md5(f"{self.id}/{key}".encode()).hexdigest()[:20]
        dump(REPORT / "definition/pages" / self.id / "visuals" / name / "visual.json", {
            "$schema": SCHEMA + "visualContainer/2.9.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": 1000 * self.n, "height": h, "width": w, "tabOrder": 1000 * self.n}, "visual": v})

    def head(self, title, sub):
        """页头：标题（用文本框的外框标题，颜色字体跟主题走）+ 页面导航 + 区域、门店下拉"""
        bare = {"background": props(show=False), "border": props(show=False)}
        self.add("title", "textbox", (G, 8, 700, 108),
                 objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": " ", "textStyle": {"fontSize": "1px"}}]}]}}]},
                 frame={**bare, "title": props(show=True, text=title, fontSize=26.0), "subTitle": props(show=True, text=sub, fontSize=13.0)})
        self.add("nav", "pageNavigator", (732, 36, 668, 48), frame=bare,
                 objects={"layout": props(cellPadding=8), "shape": props(tileShape="rectangleRounded", roundEdge=10),
                          "text": [e for st in ("default", "hover", "selected") for e in props(st, fontSize=13.0)]})
        for i, c in enumerate(("区域", "门店")):
            self.add("slicer-" + c, "slicer", (1416 + i * 252, 20, 236, 80), {"Values": [col(M, c)]},
                     objects={"data": props(mode="Dropdown"), "header": props(show=True, text=c)})

    def save(self):
        dump(REPORT / "definition/pages" / self.id / "page.json", {
            "$schema": SCHEMA + "page/2.1.0/schema.json", "name": self.id, "displayName": self.name,
            "displayOption": "FitToPage", "height": 1080, "width": 1920})


SMALL = {"categoryAxis": props(fontSize=12.0), "legend": props(fontSize=12.0)}  # 默认 9 号，在 1920 画布上偏小
# 柱子上已经标了数，就不再放数值轴和网格线
LABELS = {**SMALL, "labels": props(show=True, labelDisplayUnits=1.0, fontSize=12.0), "valueAxis": props(show=False, gridlineShow=False)}
Y25, Y24 = mea(S, "2025 销售额"), mea(S, "2024 销售额")


def embed(names):
    """把 CSV 压缩（deflate）+ base64 写进 M 表达式，和 Power BI「输入数据」存数据的办法一样"""
    rows = []
    for n in names:
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        b64 = base64.b64encode(c.compress((KIT / "sample-data" / n).read_bytes()) + c.flush()).decode()
        parts = ",\n".join(f'\t\t\t        "{b64[i:i + 4000]}"' for i in range(0, len(b64), 4000))
        rows.append(f'\t\t\t    #"{n}" = {{\n{parts}\n\t\t\t    }}')
    body = ",\n".join(rows)
    (MODEL / "definition/expressions.tmdl").write_text(f"""/// 示例数据：5 个 CSV 压缩后存在这里，刷新不用联网
expression 内嵌数据 =
\t\t\t[
{body}
\t\t\t]

/// 按文件名读一个内嵌的示例 CSV
expression 读取CSV =
\t\t(文件名 as text) as table =>
\t\tlet
\t\t    内容 = Binary.Decompress(Binary.FromText(Text.Combine(Record.Field(内嵌数据, 文件名)), BinaryEncoding.Base64), Compression.Deflate),
\t\t    表 = Csv.Document(内容, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
\t\t    提升标题 = Table.PromoteHeaders(表, [PromoteAllScalars = true])
\t\tin
\t\t    提升标题
""", encoding="utf-8")


def model():
    shutil.rmtree(MODEL, ignore_errors=True)
    shutil.copytree(BASE / "Coffee.SemanticModel", MODEL, ignore=shutil.ignore_patterns(".pbi"))
    f = MODEL / "definition/tables/销售明细.tmdl"
    s, anchor = f.read_text(encoding="utf-8"), "\t/// 杯均价 = 销售额"
    assert s.count(anchor) == 1
    f.write_text(s.replace(anchor, "\t/// 2025 年比 2024 年多卖了多少（元）\n"
                           "\tmeasure 增长额 = [2025 销售额] - [2024 销售额]\n\t\tformatString: #,##0\n\n" + anchor), encoding="utf-8")
    embed(["销售明细.csv", "门店.csv", "产品.csv", "目标.csv", "产品图片.csv"])

    f = MODEL / "definition/tables/产品.tmdl"
    s = f.read_text(encoding="utf-8")
    old = '{"单价", Int64.Type}})\n\t\t\t\tin\n\t\t\t\t    类型'
    assert s.count(old) == 1 and s.count("\tpartition 产品 = m") == 1
    s = s.replace(old, '{"单价", Int64.Type}}),\n\t\t\t\t    图片表 = 读取CSV("产品图片.csv"),\n'
                  '\t\t\t\t    合并 = Table.NestedJoin(类型, {"产品ID"}, 图片表, {"产品ID"}, "图", JoinKind.LeftOuter),\n'
                  '\t\t\t\t    展开 = Table.ExpandTableColumn(合并, "图", {"图片"}),\n'
                  '\t\t\t\t    图片类型 = Table.TransformColumnTypes(展开, {{"图片", type text}})\n\t\t\t\tin\n\t\t\t\t    图片类型')
    s = s.replace("\tpartition 产品 = m", "\t/// 产品图片（base64），给图片卡片墙用\n\tcolumn 图片\n\t\tdataType: string\n\t\tdataCategory: ImageUrl\n"
                  "\t\tsummarizeBy: none\n\t\tsourceColumn: 图片\n\n\tpartition 产品 = m")
    f.write_text(s, encoding="utf-8")


def skeleton(guids):
    shutil.rmtree(REPORT, ignore_errors=True)
    src = BASE / "Coffee.Report"
    shutil.copytree(src / "StaticResources/SharedResources", REPORT / "StaticResources/SharedResources")
    (REPORT / "StaticResources/RegisteredResources").mkdir(parents=True)
    dump(REPORT / "StaticResources/RegisteredResources" / THEME, {**load(KIT / "themes" / THEME), "name": THEME})  # 名字要和文件名一致，否则主题加载不了
    dump(REPORT / "definition/version.json", load(src / "definition/version.json"))
    ref = load(src / "definition.pbir")
    ref["datasetReference"]["byPath"]["path"] = "../" + MODEL.name
    dump(REPORT / "definition.pbir", ref)
    plat = load(src / ".platform")
    plat["metadata"]["displayName"] = "SignalCoffee"
    plat["config"]["logicalId"] = str(uuid.uuid5(uuid.NAMESPACE_URL, "NeoSunxz/powerbi-projects/signal-coffee"))
    dump(REPORT / ".platform", plat)
    pbip = load(BASE / "Coffee.pbip")
    pbip["artifacts"][0]["report"]["path"] = REPORT.name
    dump(ROOT / "SignalCoffee.pbip", pbip)
    r = load(src / "definition/report.json")
    r["themeCollection"]["customTheme"]["name"] = THEME
    packs = [p for p in r["resourcePackages"] if p["type"] == "SharedResources"]
    packs.append({"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]})
    for g in guids:
        packs.append({"name": g, "type": "CustomVisual", "items": [{"name": f"{g}.pbiviz.json", "path": f"{g}.pbiviz.json", "type": "CustomVisualMetadata"}]})
    r["resourcePackages"] = packs
    dump(REPORT / "definition/report.json", r)


def unpack(names):
    out = {}
    for n in names:
        with zipfile.ZipFile(KIT / "downloads" / f"{n}.pbiviz") as z:
            out[n] = (json.loads(z.read("package.json"))["visual"]["guid"], {m: z.read(m) for m in z.namelist() if not m.endswith("/")})
    return out


def main():
    packs = unpack(["calendar-heatmap", "bullet-chart", "dumbbell", "pareto-chart", "bump-chart", "image-cards"])
    V = {n: g for n, (g, _) in packs.items()}
    CUSTOM.update(V.values())
    model()
    skeleton(V.values())
    for g, files in packs.values():
        for m, data in files.items():
            f = REPORT / "CustomVisuals" / g / m
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)

    a = Page("overview", "经营总览")
    a.head("咖啡店 2025 经营总览", "6 家门店 · 10 款产品 · 金额单位：元 · 虚构示例数据")
    a.add("kpi", "cardVisual", (G, 120, 1888, 150), {"Data": [Y25, mea(S, "同比增长"), mea(D, "完成率"), mea(S, "2025 杯数"), mea(S, "2025 杯均价")]},
          objects={"value": props("default", fontSize=36.0, labelDisplayUnits=1.0), "label": props("default", fontSize=14.0)})
    a.add("calendar", V["calendar-heatmap"], (G, 286, 1180, 310), {"date": [col(T, "Date")], "value": [Y25]},
          "每天卖了多少", "一格一天，越亮卖得越多")
    a.add("category", "clusteredBarChart", (1212, 286, 692, 310), {"Category": [col(P, "品类")], "Y": [Y25]},
          "哪个品类卖得多", "2025 年销售额", {**LABELS, "general": props(responsive=False)}, Y25)  # 图矮，自适应会把字缩小
    a.add("trend", "lineChart", (G, 612, 1180, 452), {"Category": [col(T, "月份")], "Y": [Y25, Y24]}, "每月销售额", "2025 年和 2024 年对比，单位：元",
          {**SMALL, "valueAxis": props(fontSize=12.0, labelDisplayUnits=1.0)})
    a.add("store", "clusteredBarChart", (1212, 612, 692, 452), {"Category": [col(M, "门店")], "Y": [Y25]},
          "哪家店卖得多", "2025 年销售额", LABELS, Y25)
    a.save()

    b = Page("store", "门店达标")
    b.head("哪家店完成了目标", "2025 年实际对目标，再看比去年多了多少")
    b.add("bullet", V["bullet-chart"], (G, 120, 936, 460), {"category": [col(M, "门店")], "actual": [Y25], "target": [mea(D, "目标总额")]},
          "实际和目标", "竖线是目标")
    b.add("dumbbell", V["dumbbell"], (968, 120, 936, 460), {"category": [col(M, "门店")], "start": [Y24], "end": [Y25]},
          "2024 到 2025", "两个点的距离就是涨跌")
    b.add("table", "tableEx", (G, 596, 936, 468), {"Values": [col(M, "门店"), col(M, "区域"), col(M, "门店类型"), Y25, mea(D, "目标总额"), mea(D, "完成率"), mea(S, "同比增长"), mea(S, "2025 杯均价")]},
          "门店明细", objects={"grid": props(textSize=15.0, rowPadding=6.0), "values": props(wordWrap=False), "columnHeaders": props(wordWrap=False)}, sort=Y25)
    b.add("region", "clusteredColumnChart", (968, 596, 936, 468), {"Category": [col(M, "区域")], "Y": [Y25, Y24]}, "三个区域的两年对比", "2025 年和 2024 年销售额", LABELS)
    b.save()

    c = Page("product", "产品排名")
    c.head("哪些产品在撑销售", "10 款产品的销售贡献和每月名次")
    c.add("pareto", V["pareto-chart"], (G, 120, 936, 520), {"category": [col(P, "产品")], "value": [Y25]}, "少数产品撑起大头", "柱子是销售额，折线是累计占比")
    c.add("bump", V["bump-chart"], (968, 120, 936, 520), {"series": [col(P, "产品")], "time": [col(T, "月份")], "value": [Y25]}, "每个月的名次变化", "按当月销售额排名")
    c.add("cards", V["image-cards"], (G, 656, 1888, 408), {"category": [col(P, "产品")], "image": [col(P, "图片")], "subtitle": [col(P, "品类")], "value": [Y25], "value2": [mea(S, "2025 杯数")]},
          "产品图鉴", "按 2025 年销售额排名，点一张卡片可以筛选上面两张图",
          {"layout": props(columns=10.0, gap=14.0, radius=8.0, imageRatio="1", imageFit="cover"), "text": props(fontSize=15.0)})
    c.save()

    d = Page("growth", "增长来源")
    d.head("比去年多卖的钱从哪来", "从 2024 年到 2025 年，按门店、产品、月份拆开看")
    d.add("wf-store", "waterfallChart", (G, 120, 1888, 460), {"Category": [col(T, "年份")], "Y": [mea(S, "总销售额")], "Breakdown": [col(M, "门店")]},
          "按门店拆", "两头是两年的销售额，中间是每家店多卖或少卖的；纵轴不从 0 开始，只看增减，别比两头柱子的高矮", {"breakdown": props(maxBreakdowns=6), **LABELS})
    d.add("up-product", "clusteredBarChart", (G, 596, 936, 468), {"Category": [col(P, "产品")], "Y": [mea(S, "增长额")]},
          "按产品拆", "2025 年比 2024 年多卖的金额", LABELS, mea(S, "增长额"))
    d.add("up-month", "clusteredColumnChart", (968, 596, 936, 468), {"Category": [col(T, "月份")], "Y": [mea(S, "增长额")]},
          "按月份拆", "2025 年比 2024 年同月多卖的金额", LABELS)
    d.save()

    pages = [a, b, c, d]
    dump(REPORT / "definition/pages/pages.json", {"$schema": SCHEMA + "pagesMetadata/1.1.0/schema.json",
                                                  "pageOrder": [p.id for p in pages], "activePageName": a.id})
    print("ok", [(p.name, p.n) for p in pages])


if __name__ == "__main__":
    main()
