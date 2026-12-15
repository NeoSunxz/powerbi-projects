import hashlib
import json
import math
import zipfile
import uuid
from datetime import datetime, timezone
from pathlib import Path


PROJECT = Path(__file__).resolve().parent
ORIGINAL_REPORT = PROJECT / 'CoffeeKitTest.Report'
REPORT = PROJECT / 'CoffeeKitDesign.Report'
WORKSPACE = PROJECT.parents[1]
WIDTH = 1440
HEIGHT = 1100
COLORS = {
    'canvas': '#EFEBE5',
    'paper': '#FBF9F6',
    'ink': '#2D2A26',
    'muted': '#726B62',
    'line': '#DED7CD',
    'blue': '#2A669F',
    'gold': '#CB9054',
    'red': '#A95960',
}
SCHEMAS = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=4) + '\n', encoding='utf-8')


def identity(label):
    return hashlib.sha256(label.encode('utf-8')).hexdigest()[:20]


def literal(value, integer=False):
    if isinstance(value, bool):
        encoded = 'true' if value else 'false'
    elif isinstance(value, (int, float)):
        encoded = f'{value}{"L" if integer else "D"}'
    else:
        encoded = "'" + value.replace("'", "''") + "'"
    return {'expr': {'Literal': {'Value': encoded}}}


def fill(color):
    return {'solid': {'color': literal(color)}}


def entry(properties, selector=None):
    result = {'properties': properties}
    if selector is not None:
        result['selector'] = selector
    return [result]


def field(table, name, kind='Column'):
    return {kind: {'Expression': {'SourceRef': {'Entity': table}}, 'Property': name}}


def projection(table, name, kind='Column'):
    return {'field': field(table, name, kind), 'queryRef': f'{table}.{name}', 'nativeQueryRef': name}


def chrome(title=None, subtitle=None, background=True, padding=16):
    result = {
        'background': entry({'show': literal(background), 'color': fill(COLORS['paper']), 'transparency': literal(0)}),
        'border': entry({'show': literal(background), 'color': fill(COLORS['line']), 'radius': literal(12), 'width': literal(1)}),
        'padding': entry({side: literal(padding) for side in ['top', 'bottom', 'left', 'right']}),
        'visualHeader': entry({'show': literal(True)}),
        'title': entry({'show': literal(bool(title))}),
    }
    if title:
        result['title'] = entry({'show': literal(True), 'text': literal(title), 'fontColor': fill(COLORS['ink']), 'fontFamily': literal('Segoe UI Semibold'), 'fontSize': literal(15), 'titleWrap': literal(False)})
    if subtitle:
        result['subTitle'] = entry({'show': literal(True), 'text': literal(subtitle), 'fontColor': fill(COLORS['muted']), 'fontSize': literal(10), 'titleWrap': literal(False)})
    return result


def visual(label, visual_type, x, y, width, height, query_state=None, objects=None, container=None):
    result = {
        '$schema': SCHEMAS + 'visualContainer/2.9.0/schema.json',
        'name': identity(label),
        'position': {'x': x, 'y': y, 'width': width, 'height': height, 'z': 1000, 'tabOrder': y * WIDTH + x},
        'visual': {'visualType': visual_type, 'visualContainerObjects': container or chrome()},
    }
    if query_state:
        result['visual']['query'] = {'queryState': {role: {'projections': values} for role, values in query_state.items()}}
    if objects:
        result['visual']['objects'] = objects
    return result


def textbox(label, text, x, y, width, height, size, color, bold=False):
    paragraphs = [{'textRuns': [{'value': text, 'textStyle': {'fontFamily': 'Segoe UI', 'fontSize': f'{size}px', 'fontWeight': 'bold' if bold else 'normal', 'color': color}}], 'horizontalTextAlignment': 'left'}]
    return visual(label, 'textbox', x, y, width, height, objects={'general': entry({'paragraphs': paragraphs})}, container=chrome(background=False, padding=0))


def slicer(label, table, name, caption, x):
    objects = {
        'data': entry({'mode': literal('Dropdown')}),
        'header': entry({'show': literal(True), 'text': literal(caption), 'fontFamily': literal('Segoe UI Semibold'), 'textSize': literal(10), 'fontColor': fill(COLORS['muted'])}),
        'items': entry({'fontFamily': literal('Segoe UI'), 'textSize': literal(11), 'fontColor': fill(COLORS['ink'])}),
        'selection': entry({'singleSelect': literal(False), 'selectAllCheckboxEnabled': literal(True)}),
    }
    return visual(label, 'slicer', x, 24, 208, 80, {'Values': [projection(table, name)]}, objects, chrome(padding=8))


def card(label, names):
    value_font = min(28, max(12, math.floor(HEIGHT * 0.028)))
    label_font = min(14, max(8, math.floor(value_font * 0.55)))
    height = 32 + 2 + math.ceil(value_font * 1.5) + math.ceil(max(label_font, 12) * 1.5) + 2
    instance = {'id': 'default'}
    objects = {
        'value': entry({'fontSize': literal(value_font), 'fontColor': fill(COLORS['blue']), 'bold': literal(True), 'labelDisplayUnits': literal('1')}, instance),
        'label': entry({'fontSize': literal(label_font), 'fontColor': fill(COLORS['muted']), 'show': literal(True), 'position': literal('belowValue')}, instance),
        'outline': entry({'show': literal(False)}, instance),
        'padding': entry({'paddingUniform': literal(8, integer=True)}, instance),
        'layout': entry({'paddingUniform': literal(0, integer=True), 'orientation': literal('0'), 'columnCount': literal(len(names), integer=True), 'rowCount': literal(1, integer=True), 'style': literal('Table'), 'customizeLines': literal(True), 'gridlineWidth': literal(1), 'gridlineColor': fill(COLORS['line']), 'gridlineTransparency': literal(0)}, instance),
    }
    container = chrome(padding=8)
    container['spacing'] = entry({'customizeSpacing': literal(True), 'verticalSpacing': literal(2)}, instance)
    return visual(label, 'cardVisual', 32, 136, 1376, height, {'Data': [projection(table, name, 'Measure') for table, name in names]}, objects, container)


def year_filter(label):
    return {
        'name': 'Filter' + hashlib.sha256(label.encode()).hexdigest()[:24],
        'field': field('日期', '年份'),
        'type': 'Categorical',
        'howCreated': 'User',
        'isLockedInViewMode': True,
        'filter': {'Version': 2, 'From': [{'Name': 'calendar', 'Entity': '日期', 'Type': 0}], 'Where': [{'Condition': {'In': {'Expressions': [{'Column': {'Expression': {'SourceRef': {'Source': 'calendar'}}, 'Property': '年份'}}], 'Values': [[{'Literal': {'Value': '2025L'}}]]}}}]},
    }


def make_page(name, display_name, template, with_year=True):
    page = {
        '$schema': template['$schema'],
        'name': name,
        'displayName': display_name,
        'displayOption': 'FitToPage',
        'width': WIDTH,
        'height': HEIGHT,
        'objects': {'background': entry({'color': fill(COLORS['canvas']), 'transparency': literal(0)})},
    }
    if with_year:
        page['filterConfig'] = {'filters': [year_filter(name)]}
    return page


def custom_objects(values):
    return {group: entry({key: fill(value) if isinstance(value, str) and value.startswith('#') else literal(value) for key, value in properties.items()}) for group, properties in values.items()}


def custom(label, package, x, y, width, height, roles, title, subtitle, settings):
    settings['text'] = {'useTheme': False, 'fontFamily': 'Segoe UI', 'fontSize': 13, 'color': COLORS['ink']}
    return visual(label, package['guid'], x, y, width, height, roles, custom_objects(settings), chrome(title, subtitle))


def persist_page(page, visuals):
    folder = REPORT / 'definition' / 'pages' / page['name']
    write_json(folder / 'page.json', page)
    for item in visuals:
        write_json(folder / 'visuals' / item['name'] / 'visual.json', item)


def main():
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    backup = WORKSPACE / 'output' / 'backups' / f'coffee-report-before-design-{timestamp}.zip'
    backup.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(backup, 'x', zipfile.ZIP_DEFLATED) as archive:
        for source in ORIGINAL_REPORT.rglob('*'):
            if source.is_file() and '.pbi' not in source.relative_to(ORIGINAL_REPORT).parts:
                archive.write(source, source.relative_to(ORIGINAL_REPORT))
    binding = read_json(ORIGINAL_REPORT / 'definition.pbir')
    binding['$schema'] = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json'
    write_json(REPORT / 'definition.pbir', binding)
    write_json(REPORT / 'definition' / 'version.json', read_json(ORIGINAL_REPORT / 'definition' / 'version.json'))
    shortcut = read_json(PROJECT / 'CoffeeKitTest.pbip')
    shortcut['$schema'] = 'https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json'
    shortcut['artifacts'] = [{'report': {'path': REPORT.name}}]
    write_json(PROJECT / 'CoffeeKitDesign.pbip', shortcut)
    platform = read_json(ORIGINAL_REPORT / '.platform')
    platform['metadata']['displayName'] = 'CoffeeKitDesign'
    platform['config']['logicalId'] = str(uuid.uuid5(uuid.NAMESPACE_URL, str(REPORT)))
    write_json(REPORT / '.platform', platform)
    packages = {}
    resources = []
    for source in sorted((PROJECT / 'components').glob('*.pbiviz')):
        with zipfile.ZipFile(source) as archive:
            metadata = json.loads(archive.read('package.json'))
            guid = metadata['visual']['guid']
            destination = REPORT / 'CustomVisuals' / guid
            for member in archive.infolist():
                target = destination / member.filename
                if not target.resolve().is_relative_to(destination.resolve()):
                    raise ValueError('Invalid package path')
                if not member.is_dir():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(member))
            payload = Path(metadata['resources'][0]['file']).name
            packages[source.stem] = {'guid': guid, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
            resources.append({'name': guid, 'type': 'CustomVisual', 'items': [{'name': payload, 'path': payload, 'type': 'CustomVisualMetadata'}]})
    theme_name = 'OatLatteCoffee-9f40bc17.json'
    theme = read_json(PROJECT / 'themes' / 'oat-latte.json')
    theme['name'] = theme_name
    theme['secondLevelElements'] = COLORS['muted']
    for text_class in theme['textClasses'].values():
        text_class['fontFace'] = 'Segoe UI'
    write_json(REPORT / 'StaticResources' / 'RegisteredResources' / theme_name, theme)
    report = read_json(ORIGINAL_REPORT / 'definition' / 'report.json')
    report['themeCollection']['customTheme'] = {'name': theme_name, 'type': 'RegisteredResources', 'reportVersionAtImport': {'visual': '2.9.0', 'page': '2.0.0', 'report': '3.3.0'}}
    report['resourcePackages'] = resources + [{'name': 'RegisteredResources', 'type': 'RegisteredResources', 'items': [{'name': theme_name, 'path': theme_name, 'type': 'CustomTheme'}]}]
    report.setdefault('settings', {})['defaultFilterActionIsDataFilter'] = True
    write_json(REPORT / 'definition' / 'report.json', report)
    template = read_json(ORIGINAL_REPORT / 'definition' / 'pages' / 'ComponentTest' / 'page.json')
    overview = make_page('ComponentTest', '01 经营概览', template)
    overview_visuals = [
        textbox('overview-eyebrow', 'COFFEE / YEAR IN REVIEW', 32, 16, 600, 24, 12, COLORS['blue'], True),
        textbox('overview-title', '把每一天，变成好生意', 32, 40, 800, 56, 32, COLORS['ink'], True),
        textbox('overview-description', '2025 年度经营概览 · 6 家门店 · 金额单位：人民币元', 32, 96, 840, 28, 15, COLORS['muted']),
        slicer('overview-area', '门店', '区域', '区域', 976),
        slicer('overview-store', '门店', '门店', '门店', 1200),
        card('overview-metrics', [('销售明细', '总销售额'), ('销售明细', '总杯数'), ('目标', '年度完成率'), ('销售明细', '销售额同比')]),
        custom('overview-calendar', packages['calendar-heatmap'], 32, 264, 1376, 304, {'date': [projection('日期', '日期')], 'value': [projection('销售明细', '总销售额', 'Measure')]}, '01 / 每日销售节奏', '一格一天，颜色越深，销售额越高', {'colors': {'useTheme': False, 'lowColor': '#E7EEF4', 'highColor': COLORS['blue'], 'emptyColor': '#E7E1D8'}, 'layout': {'mondayFirst': True, 'showMonths': True, 'cornerRadius': 2}, 'legend': {'show': True, 'position': 'bottomRight', 'labelType': 'text', 'lowText': '较低', 'highText': '较高', 'fontSize': 12}}),
        custom('overview-bullet', packages['bullet-chart'], 32, 592, 672, 432, {'category': [projection('门店', '门店')], 'actual': [projection('销售明细', '总销售额', 'Measure')], 'target': [projection('目标', '年度目标销售额', 'Measure')]}, '02 / 门店目标达成', '按年度完成率排序 · 竖线代表 100% 目标', {'colors': {'useTheme': False, 'barColor': COLORS['blue'], 'missColor': COLORS['red'], 'targetColor': COLORS['ink'], 'bandColor': '#DCE4EC'}, 'layout': {'scale': 'rate', 'sort': 'rate', 'barHeight': 14, 'missHighlight': True}, 'labels': {'showValue': True, 'showRate': True, 'unit': 'auto', 'showLegend': True}}),
        custom('overview-pareto', packages['pareto-chart'], 728, 592, 680, 432, {'category': [projection('产品', '产品')], 'value': [projection('销售明细', '总销售额', 'Measure')]}, '03 / 产品贡献结构', '按销售额降序 · 折线为累计贡献，虚线为 80%', {'colors': {'useTheme': False, 'barColor': COLORS['blue'], 'lineColor': COLORS['gold']}, 'layout': {'maxBars': 10, 'dimRest': True}, 'threshold': {'show': True, 'value': 80}, 'labels': {'showValue': True, 'unit': 'auto', 'showCumulative': 'cross', 'showCallout': True}}),
        textbox('overview-footer', '年度口径固定为 2025；区域与门店筛选作用于整页。点击每日销售或产品柱，不改变年度目标面板。', 32, 1048, 1376, 28, 13, COLORS['muted']),
    ]
    protected = [identity('overview-metrics'), identity('overview-bullet')]
    overview['visualInteractions'] = [{'source': identity(source), 'target': target, 'type': 'NoFilter'} for source in ['overview-calendar', 'overview-pareto'] for target in protected]
    overview['visualInteractions'] += [{'source': identity(source), 'target': identity(target), 'type': 'DataFilter'} for source, target in [('overview-bullet', 'overview-calendar'), ('overview-bullet', 'overview-pareto'), ('overview-calendar', 'overview-pareto'), ('overview-pareto', 'overview-calendar')]]
    persist_page(overview, overview_visuals)
    product_page_id = identity('coffee-product-page')
    product_page = make_page(product_page_id, '02 产品表现', template)
    product_visuals = [
        textbox('product-eyebrow', 'COFFEE / PRODUCT COLLECTION', 32, 16, 700, 24, 12, COLORS['blue'], True),
        textbox('product-title', '找到下一杯畅销款', 32, 40, 800, 56, 32, COLORS['ink'], True),
        textbox('product-description', '2025 产品表现 · 月度名次与全年销售一览', 32, 96, 840, 28, 15, COLORS['muted']),
        slicer('product-category', '产品', '品类', '品类', 976),
        slicer('product-store', '门店', '门店', '门店', 1200),
        card('product-metrics', [('销售明细', '总销售额'), ('销售明细', '总杯数'), ('销售明细', '平均每杯售价'), ('门店', '营业门店数')]),
        custom('product-bump', packages['bump-chart'], 32, 264, 1376, 344, {'series': [projection('产品', '产品')], 'time': [projection('日期', '年月')], 'value': [projection('销售明细', '总销售额', 'Measure')]}, '01 / 月度销售排名', '每条线代表一款产品 · 名次按当月销售额计算', {'colors': {'useTheme': True, 'mutedColor': '#B8B1A7'}, 'layout': {'emphasis': 'changed', 'order': 'auto', 'lineWidth': 3, 'curve': True}, 'labels': {'showStart': True, 'showEnd': True, 'showRankInDot': False}}),
        custom('product-images', packages['image-cards'], 32, 632, 1376, 392, {'category': [projection('产品', '产品')], 'image': [projection('产品', '图片')], 'subtitle': [projection('产品', '品类')], 'value': [projection('销售明细', '总销售额', 'Measure')], 'value2': [projection('销售明细', '总杯数', 'Measure')]}, '02 / 产品销售图鉴', '按销售额排序 · 主数值为销售额，副数值为杯数；向下滚动查看全部产品', {'colors': {'useTheme': False, 'accent': COLORS['blue'], 'cardColor': COLORS['paper']}, 'layout': {'columns': 5, 'gap': 14, 'radius': 10, 'imageRatio': '0.75', 'imageFit': 'contain', 'sort': 'desc'}, 'labels': {'showRank': True, 'topN': 3, 'showBar': True, 'unit': 'auto'}}),
        textbox('product-footer', '可按品类或门店筛选；点击排名线或产品卡片，可交叉查看该产品的表现。数据为虚构咖啡店测试样例。', 32, 1048, 1376, 28, 13, COLORS['muted']),
    ]
    product_page['visualInteractions'] = [{'source': identity(source), 'target': identity(target), 'type': 'DataFilter'} for source, target in [('product-bump', 'product-images'), ('product-images', 'product-bump'), ('product-bump', 'product-metrics'), ('product-images', 'product-metrics')]]
    persist_page(product_page, product_visuals)
    timeline_page_id = identity('coffee-timeline-page')
    timeline_page = make_page(timeline_page_id, '03 大事记', template, with_year=False)
    timeline_visuals = [
        textbox('timeline-eyebrow', 'COFFEE / MILESTONES', 32, 16, 700, 24, 12, COLORS['blue'], True),
        textbox('timeline-title', '这一年，发生了什么', 32, 40, 800, 56, 32, COLORS['ink'], True),
        textbox('timeline-description', '2024–2025 年度大事记 · 一条时间轴排完', 32, 96, 840, 28, 15, COLORS['muted']),
        slicer('timeline-year', '日期', '年份', '年份', 976),
        slicer('timeline-category', '大事记', '类别', '类别', 1200),
        custom('timeline-main', packages['timeline-chart'], 32, 160, 1376, 760, {'date': [projection('大事记', '日期')], 'title': [projection('大事记', '事件')], 'category': [projection('大事记', '类别')], 'detail': [projection('大事记', '说明')]}, '01 / 里程碑时间轴', '一行一件事 · 卡片上下交错，挨得近自动错层；点卡片可筛选同页其他图', {'layout': {'orientation': 'auto', 'proportional': False}, 'card': {'showDetail': True, 'dateFormat': 'ymd', 'maxWidth': 190}, 'axis': {'tick': 'auto', 'lineWidth': 2, 'showToday': False}, 'legend': {'show': True, 'position': 'top'}}),
        textbox('timeline-footer', '筛选年份或类别可看对应事件；全公司事件没有门店ID，不在门店筛选里。数据为虚构咖啡店测试样例。', 32, 1048, 1376, 28, 13, COLORS['muted']),
    ]
    timeline_page['visualInteractions'] = [{'source': identity('timeline-main'), 'target': identity('timeline-main'), 'type': 'DataFilter'}]
    persist_page(timeline_page, timeline_visuals)
    index_path = REPORT / 'definition' / 'pages' / 'pages.json'
    index = read_json(ORIGINAL_REPORT / 'definition' / 'pages' / 'pages.json')
    index['pageOrder'] = list(dict.fromkeys(['ComponentTest', product_page_id, timeline_page_id] + index.get('pageOrder', [])))
    index['activePageName'] = 'ComponentTest'
    write_json(index_path, index)
    manifest = {'backup': str(backup), 'componentPackages': packages, 'pages': [{'name': page['name'], 'displayName': page['displayName'], 'visualCount': len(items)} for page, items in [(overview, overview_visuals), (product_page, product_visuals), (timeline_page, timeline_visuals)]], 'modelModified': False, 'componentSourceModified': False}
    write_json(PROJECT / 'validation' / 'report-design-manifest.json', manifest)
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == '__main__':
    main()
