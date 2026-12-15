import base64
import csv
import hashlib
import json
import sys
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import jsonschema


PROJECT = Path(__file__).resolve().parents[1]
RESULTS = []


def check(name, passed, actual=None):
    RESULTS.append({'check': name, 'passed': bool(passed), 'actual': actual})


def read_csv(name):
    with (PROJECT / 'data' / f'{name}.csv').open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def unique(rows, fields):
    keys = [tuple(row[field] for field in fields) for row in rows]
    return len(keys) == len(set(keys))


sales = read_csv('销售明细')
stores = read_csv('门店')
products = read_csv('产品')
targets = read_csv('目标')
images = read_csv('产品图片')
milestones = read_csv('大事记')
store_ids = {row['门店ID'] for row in stores}
product_ids = {row['产品ID'] for row in products}
prices = {row['产品ID']: Decimal(row['单价']) for row in products}
calendar = {date(2024, 1, 1) + timedelta(days=offset) for offset in range(731)}

for name, rows, fields, expected in [
    ('销售明细', sales, ['日期', '门店ID', '产品ID'], 38680),
    ('门店', stores, ['门店ID'], 6),
    ('产品', products, ['产品ID'], 10),
    ('目标', targets, ['门店ID', '年份'], 6),
    ('大事记', milestones, ['日期', '事件'], 14),
    ('产品图片', images, ['产品ID'], 10),
]:
    check(f'{name}: row count', len(rows) == expected, len(rows))
    check(f'{name}: unique grain', unique(rows, fields))
    if name == '大事记':
        # 门店ID 可空：空的是全公司事件
        check(f'{name}: no empty values', all(row['日期'].strip() and row['事件'].strip() and row['类别'].strip() for row in rows))
    else:
        check(f'{name}: no empty values', all(value.strip() for row in rows for value in row.values()))

check('Sales store foreign keys', all(row['门店ID'] in store_ids for row in sales))
check('Sales product foreign keys', all(row['产品ID'] in product_ids for row in sales))
check('Target store foreign keys', all(row['门店ID'] in store_ids for row in targets))
check('Target year', all(row['年份'] == '2025' for row in targets))
check('Milestone store foreign keys', all(row['门店ID'] == '' or row['门店ID'] in store_ids for row in milestones))
check('Date coverage', {date.fromisoformat(row['日期']) for row in sales} == calendar)
check('Image coverage', {row['产品ID'] for row in images} == product_ids)
check('Positive quantity and amounts', all(int(row['杯数']) > 0 and Decimal(row['销售额']) > 0 for row in sales))
check('Revenue reconciles to price times cups', all(Decimal(row['销售额']) == prices[row['产品ID']] * int(row['杯数']) for row in sales))
check('Image text limit', max(len(row['图片']) for row in images) < 32766)
image_payloads_valid = True
for row in images:
    try:
        prefix, payload = row['图片'].split(',', 1)
        image_payloads_valid &= prefix.startswith('data:image/') and ';base64' in prefix
        image_payloads_valid &= bool(base64.b64decode(payload, validate=True))
    except (ValueError, TypeError):
        image_payloads_valid = False
check('Image data URI payloads', image_payloads_valid)

year_sales = defaultdict(Decimal)
store_sales = defaultdict(Decimal)
product_sales = defaultdict(Decimal)
month_sales = defaultdict(Decimal)
for row in sales:
    amount = Decimal(row['销售额'])
    year_sales[row['日期'][:4]] += amount
    store_sales[(row['日期'][:4], row['门店ID'])] += amount
    product_sales[row['产品ID']] += amount
    month_sales[row['日期'][:7]] += amount
for year, expected in [('2024', 2048282), ('2025', 2152694)]:
    check(f'{year} revenue', year_sales[year] == expected, str(year_sales[year]))
check('Total revenue', sum(year_sales.values()) == 4200976, str(sum(year_sales.values())))
check('Total cups', sum(int(row['杯数']) for row in sales) == 201606)
target_total = sum(Decimal(row['目标销售额']) for row in targets)
check('Annual targets', target_total == 2180000, str(target_total))
check('Product shares sum to one', sum(product_sales.values()) == sum(year_sales.values()))

schema_files = [
    ('version', 'CoffeeKitTest.Report/definition/version.json'),
    ('pbip', 'CoffeeKitTest.pbip'),
    ('pbism', 'CoffeeKitTest.SemanticModel/definition.pbism'),
    ('pbir', 'CoffeeKitTest.Report/definition.pbir'),
    ('report', 'CoffeeKitTest.Report/definition/report.json'),
    ('pages', 'CoffeeKitTest.Report/definition/pages/pages.json'),
    ('page', 'CoffeeKitTest.Report/definition/pages/ComponentTest/page.json'),
]
SCHEMA_RELAXATIONS = [
    'pbip/pbism/pbir: $schema treated as optional; Power BI Desktop omits it in files it saves, '
    'while the published Microsoft schema lists it as required',
    'report: $schema accepts any 3.x version URI; the vendored schema pins 3.1.0 but Desktop '
    'resaves report definitions at newer 3.x versions (currently 3.3.0)',
    'both relaxations only touch the $schema declaration, all other structural rules stay strict',
]


def load_schema(name):
    schema = json.loads((PROJECT / 'validation' / 'schemas' / f'{name}.json').read_text(encoding='utf-8'))
    if name in ('pbip', 'pbism', 'pbir'):
        schema['required'] = [field for field in schema.get('required', []) if field != '$schema']
    if name == 'report':
        schema['properties']['$schema'] = {
            'type': 'string',
            'pattern': r'^https://developer\.microsoft\.com/json-schemas/fabric/item/report/definition/report/3\.[0-9]+\.[0-9]+/schema\.json$',
        }
    return schema


for schema_name, relative_path in schema_files:
    schema = load_schema(schema_name)
    document = json.loads((PROJECT / relative_path).read_text(encoding='utf-8'))
    errors = list(jsonschema.Draft7Validator(schema).iter_errors(document))
    check(f'PBIR {schema_name} schema', not errors, [error.message for error in errors])

metadata = json.loads((PROJECT / 'validation' / 'model-inspection.json').read_text(encoding='utf-8'))
check('MCP table inspection', metadata['tables']['summary']['successCount'] == 6)
check('MCP model column count', sum(len(table['columns']) for table in metadata['columns']['data']) == 30)
measures = [measure for table in metadata['measures']['data'] for measure in table['measures']]
check('MCP measures and formats', len(measures) == 14 and all(measure.get('formatString') for measure in measures))
relationships = metadata['relationships']['data']
check('MCP relationships', len(relationships) == 6 and all(
    relationship['fromCardinality'] == 'Many'
    and relationship['toCardinality'] == 'One'
    and relationship['crossFilteringBehavior'] == 'OneDirection'
    and relationship['isActive']
    for relationship in relationships
))
packages = sorted((PROJECT / 'components').glob('*.pbiviz'))
check('Six component packages', len(packages) == 6)
for package in packages:
    with zipfile.ZipFile(package) as archive:
        check(f'{package.name}: ZIP integrity', archive.testzip() is None)
manifest = json.loads((PROJECT / 'validation' / 'source-hashes.json').read_text(encoding='utf-8'))
for source_file in sorted((PROJECT / 'data').glob('*.csv')):
    expected = manifest['files'].get(source_file.name, {}).get('sha256')
    actual = hashlib.sha256(source_file.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    check(f'{source_file.name}: unchanged source', expected == actual, actual)

result = {
    'scope': 'CSV reconciliation, PBIR schema, offline MCP metadata and package integrity; no M refresh or DAX execution',
    'schemaRelaxations': SCHEMA_RELAXATIONS,
    'passed': sum(item['passed'] for item in RESULTS),
    'total': len(RESULTS),
    'checks': RESULTS,
    'baseline': {
        'yearSales': {key: str(value) for key, value in sorted(year_sales.items())},
        'storeYearSales': [{'year': key[0], 'storeId': key[1], 'sales': str(value)} for key, value in sorted(store_sales.items())],
        'productSales': {key: str(value) for key, value in sorted(product_sales.items())},
        'monthSales': {key: str(value) for key, value in sorted(month_sales.items())},
        'completion2025': str(year_sales['2025'] / target_total),
    },
}
(PROJECT / 'validation' / 'source-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=4) + '\n', encoding='utf-8')
print(json.dumps({'passed': result['passed'], 'total': result['total'], 'failed': [item for item in RESULTS if not item['passed']], 'yearSales': result['baseline']['yearSales']}, ensure_ascii=False))
sys.exit(0 if result['passed'] == result['total'] else 1)
