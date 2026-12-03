"""Generate PBIR report (v2, 'Formwork' style): warm canvas, flat rounded cards, black + yellow accents.
Pages: Management overview, Purchasing buy plan, Lifecycle & stocking stage, Method & data checks."""
import json, os, shutil, hashlib
R = '/mnt/user-data/outputs/pbip/Condensers Power BI.Report'
D = f'{R}/definition'
shutil.rmtree(f'{D}/pages', ignore_errors=True)
os.makedirs(f'{D}/pages', exist_ok=True)
os.makedirs(f'{R}/StaticResources/RegisteredResources', exist_ok=True)
VC = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.1.0/schema.json'
PG = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json'

# palette (from reference design)
CANVAS, CARD, LINE = '#EDECE8', '#FBFBF9', '#E6E5E0'
INK, MUTED, FAINT = '#141414', '#8C8B86', '#B9B8B3'
YEL, YEL_L, GREY, GREY_L, RED, GREEN = '#F5C400', '#F9DF7A', '#A6A5A0', '#D6D5D0', '#E5484D', '#2E9E5B'
DARK, DARK_LINE, DARK_TXT = '#161616', '#2A2A2A', '#9E9D98'
AS_AT = 'As at Sun 29 Nov 2026  ·  data to Oct 2026'

def lit(v):
    if isinstance(v, bool): return {'expr': {'Literal': {'Value': 'true' if v else 'false'}}}
    if isinstance(v, (int, float)): return {'expr': {'Literal': {'Value': f'{v}D'}}}
    return {'expr': {'Literal': {'Value': f"'{v}'"}}}
def col(c): return {'solid': {'color': lit(c)}}
def M(name): return ('M', 'Key Measures', name)
def C(t, c): return ('C', t, c)
def fexpr(f):
    k, t, n = f
    return {('Measure' if k == 'M' else 'Column'): {'Expression': {'SourceRef': {'Entity': t}}, 'Property': n}}
def proj(f, display=None):
    p = {'field': fexpr(f), 'queryRef': f'{f[1]}.{f[2]}', 'nativeQueryRef': f[2]}
    if display: p['displayName'] = display
    return p
OFF = lambda: [{'properties': {'show': lit(False)}}]

MS = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainerMobileState/2.3.0/schema.json'
MW = 320          # phone canvas width used for the mobile layout

class Page:
    def __init__(self, name, display):
        self.name, self.display, self.n, self.pm = name, display, 0, None
        self.dir = f'{D}/pages/{name}'
        os.makedirs(self.dir, exist_ok=True)
        json.dump({'$schema': PG, 'name': name, 'displayName': display, 'displayOption': 'FitToPage', 'height': 720, 'width': 1280},
                  open(f'{self.dir}/page.json', 'w'), indent=2)
    def m(self, x, y, w, h, objects=None, vco=None):
        """Phone-layout position for the NEXT visual added (None = desktop only)."""
        self.pm = (x, y, w, h, objects, vco)
    def add(self, vtype, x, y, w, h, roles=None, title=None, objects=None, vco=None, sort=None, extra=None):
        self.n += 1
        vname = hashlib.md5(f'{self.name}{self.n}'.encode()).hexdigest()[:20]
        visual = {'visualType': vtype}
        if roles:
            visual['query'] = {'queryState': {role: {'projections': [proj(*f) if isinstance(f[0], tuple) else proj(f) for f in fields]}
                                              for role, fields in roles.items()}}
            if sort:
                visual['query']['sortDefinition'] = {'sort': [{'field': fexpr(s[0]), 'direction': s[1]} for s in sort], 'isDefaultSort': False}
        if objects: visual['objects'] = objects
        v = dict(vco or {})
        if title is not None:
            v.setdefault('title', [{'properties': {'show': lit(True), 'text': lit(title)}}])
        if v: visual['visualContainerObjects'] = v
        if extra: visual.update(extra)
        body = {'$schema': VC, 'name': vname, 'position': {'x': x, 'y': y, 'z': self.n * 100, 'width': w, 'height': h, 'tabOrder': self.n * 100},
                'visual': visual}
        os.makedirs(f'{self.dir}/visuals/{vname}', exist_ok=True)
        json.dump(body, open(f'{self.dir}/visuals/{vname}/visual.json', 'w'), indent=2)
        if self.pm:
            mx, my, mw, mh, mobj, mvco = self.pm
            mob = {'$schema': MS, 'position': {'x': mx, 'y': my, 'z': self.n * 100, 'width': mw, 'height': mh, 'tabOrder': self.n * 100}}
            if mobj is None:   # phone defaults: smaller text so tables and charts fit 320 px
                sm = lambda k, v: [{'properties': {k: lit(v)}}]
                if vtype in ('tableEx', 'pivotTable'):
                    mobj = {'values': sm('fontSize', 8), 'columnHeaders': sm('fontSize', 8), 'total': sm('fontSize', 8)}
                    if vtype == 'pivotTable': mobj['rowHeaders'] = sm('fontSize', 8)
                elif vtype in ('columnChart', 'clusteredColumnChart', 'clusteredBarChart', 'lineChart'):
                    mobj = {'categoryAxis': sm('fontSize', 7), 'valueAxis': sm('fontSize', 7), 'legend': sm('fontSize', 8)}
                    if vtype != 'lineChart': mobj['labels'] = sm('fontSize', 7)
            if mobj: mob['objects'] = mobj
            if mvco: mob['visualContainerObjects'] = mvco
            json.dump(mob, open(f'{self.dir}/visuals/{vname}/mobile.json', 'w'), indent=2)
            self.pm = None

def bg(color, radius=18, border=None):
    return {'background': [{'properties': {'show': lit(True), 'color': col(color), 'transparency': lit(0)}}],
            'border': [{'properties': {'show': lit(True), 'color': col(border or color), 'radius': lit(radius)}}],
            'dropShadow': OFF(), 'visualHeader': OFF()}
def clear():
    return {'background': OFF(), 'border': OFF(), 'dropShadow': OFF(), 'visualHeader': OFF(), 'title': OFF()}

def run(text, size=10, color=INK, bold=False, font=None):
    st = {'fontSize': f'{size}pt', 'color': color}
    if bold: st['fontWeight'] = 'bold'
    if font: st['fontFamily'] = font
    return {'value': text, 'textStyle': st}
def gen(paras): return {'general': [{'properties': {'paragraphs': paras}}]}
def text(p, x, y, w, h, paras, vco=None, pad=(6, 4)):
    p.add('textbox', x, y, w, h, objects=gen(paras),
          vco={**clear(), 'padding': [{'properties': {'top': lit(pad[0]), 'left': lit(pad[1]), 'right': lit(pad[1]), 'bottom': lit(2)}}], **(vco or {})})

SLICER_VCO = lambda: {**bg(CARD, 22, LINE), 'title': OFF(), 'padding': [{'properties': {'top': lit(2), 'bottom': lit(2), 'left': lit(10), 'right': lit(10)}}]}
def family_slicer(p, x, y, w, h):
    """Car family filter: synced on every page, Select all + search."""
    p.add('slicer', x, y, w, h, roles={'Values': [(C('Family', 'Family'), 'Car family')]},
          objects={'data': [{'properties': {'mode': lit('Dropdown')}}],
                   'selection': [{'properties': {'selectAllCheckboxEnabled': lit(True), 'singleSelect': lit(False)}}],
                   'general': [{'properties': {'selfFilterEnabled': lit(True)}}],
                   'header': [{'properties': {'show': lit(True), 'fontColor': col(MUTED), 'textSize': lit(9)}}],
                   'items': [{'properties': {'fontColor': col(INK), 'textSize': lit(10)}}]},
          vco=SLICER_VCO(), extra={'syncGroup': {'groupName': 'CarFamily', 'fieldChanges': True, 'filterChanges': True}})

def slicer(p, x, y, w, h, field, label, single=False, search=False):
    p.add('slicer', x, y, w, h, roles={'Values': [(field, label)]},
          objects={'data': [{'properties': {'mode': lit('Dropdown')}}],
                   'selection': [{'properties': {'selectAllCheckboxEnabled': lit(not single), 'singleSelect': lit(single)}}],
                   **({'general': [{'properties': {'selfFilterEnabled': lit(True)}}]} if search else {}),
                   'header': [{'properties': {'show': lit(True), 'fontColor': col(MUTED), 'textSize': lit(9)}}],
                   'items': [{'properties': {'fontColor': col(INK), 'textSize': lit(10)}}]},
          vco=SLICER_VCO())

def navigator(p):
    """Pill page-switcher across the top (desktop; styled in the theme). The phone app has its own page list."""
    p.add('pageNavigator', 340, 2, 712, 32, vco={**clear(), 'padding': [{'properties': {'top': lit(0), 'bottom': lit(0), 'left': lit(0), 'right': lit(0)}}]})

def header(p, title, sub, tab):
    """Desktop: brand + nav (row 1), big title (left), 'as at' pill + synced car-family slicer (right).
    Phone: brand, title, as-at pill, family slicer stacked (y 0-176)."""
    brand = [{'textRuns': [run('■ ', 13, YEL, True), run('Automotive parts distributor', 12, INK, True, 'Segoe UI Semibold'),
                           run('   ' + tab, 9, MUTED)]}]
    p.m(0, 0, MW, 28); text(p, 16, 2, 318, 34, brand)
    navigator(p)
    p.m(0, 26, MW, 58, objects=gen([{'textRuns': [run(title, 16, INK, True, 'Segoe UI Semibold')]},
                                    {'textRuns': [run(sub, 8, MUTED)]}]))
    text(p, 16, 34, 734, 64, [{'textRuns': [run(title, 24, INK, True, 'Segoe UI Semibold')]},
                              {'textRuns': [run(sub, 9, MUTED)]}], pad=(0, 4))
    p.m(0, 88, MW, 32)
    text(p, 756, 44, 296, 38, [{'textRuns': [run('◷  ' + AS_AT, 9, '#FFFFFF', True)]}],
         vco={**bg(INK, 20), 'padding': [{'properties': {'top': lit(8), 'left': lit(14), 'bottom': lit(0)}}]})
    p.m(0, 124, MW, 52)
    family_slicer(p, 1062, 38, 202, 52)
    return 182     # next free y on the phone layout

def card(p, x, y, w, h, measure, label, value_color=INK, size=20, label_color=MUTED, dark=False, label_size=9):
    p.add('card', x, y, w, h, roles={'Values': [(M(measure), label)]},
          objects={'labels': [{'properties': {'color': col(value_color), 'fontSize': lit(size), 'labelDisplayUnits': lit(1)}}],
                   'categoryLabels': [{'properties': {'show': lit(True), 'color': col(label_color), 'fontSize': lit(label_size)}}]},
          vco={**(clear() if dark else bg(CARD, 18, LINE)), 'title': OFF(),
               'padding': [{'properties': {'top': lit(0), 'bottom': lit(0), 'left': lit(4), 'right': lit(4)}}]})
def mcard_obj(size, label_size=8):   # smaller fonts for cards on the phone
    return {'labels': [{'properties': {'fontSize': lit(size)}}], 'categoryLabels': [{'properties': {'fontSize': lit(label_size)}}]}

def table(p, x, y, w, h, values, title, sort=None, extra_obj=None):
    obj = {'columnHeaders': [{'properties': {'fontColor': col(MUTED), 'backColor': col(CARD), 'wordWrap': lit(True), 'fontSize': lit(9)}}],
           'values': [{'properties': {'backColorPrimary': col(CARD), 'backColorSecondary': col(CARD), 'fontColorPrimary': col(INK),
                                      'fontColorSecondary': col(INK), 'fontSize': lit(9)}}],
           'grid': [{'properties': {'gridHorizontal': lit(True), 'gridHorizontalColor': col(LINE), 'gridVertical': lit(False), 'rowPadding': lit(4)}}],
           'total': [{'properties': {'totals': lit(False)}}]}
    if extra_obj: obj.update(extra_obj)
    p.add('tableEx', x, y, w, h, roles={'Values': values}, title=title, sort=sort, objects=obj, vco={**bg(CARD, 18, LINE)})

def databar(measure, color=YEL):
    return {'properties': {'dataBars': {'positiveColor': col(color), 'negativeColor': col(RED), 'axisColor': col(LINE),
                                         'reverseDirection': lit(False), 'hideText': lit(False)}},
            'selector': {'metadata': f'Key Measures.{measure}'}}
def series(pairs):
    return [{'properties': {'fill': col(c)}, 'selector': {'metadata': f'Key Measures.{m}'}} for m, c in pairs]
def legend_top(): return [{'properties': {'show': lit(True), 'position': lit('TopRight'), 'fontSize': lit(9), 'labelColor': col(MUTED)}}]
def axes():
    return {'valueAxis': [{'properties': {'gridlineShow': lit(True), 'gridlineColor': col(LINE), 'labelColor': col(MUTED), 'fontSize': lit(8)}}],
            'categoryAxis': [{'properties': {'labelColor': col(MUTED), 'fontSize': lit(8)}}]}
def bullets(p, x, y, w, h, heading, items, size=9.5):
    paras = [{'textRuns': [run(heading, 11, INK, True, 'Segoe UI Semibold')]}]
    for it in items:
        paras.append({'textRuns': [run('■  ', 7, YEL, True), run(it, size, '#3A3A37')]})
    text(p, x, y, w, h, paras, vco={**bg(CARD, 18, LINE)}, pad=(10, 14))
def dark_base(p, x, y, w, h, radius=22):
    text(p, x, y, w, h, [{'textRuns': [run(' ', 1)]}], vco=bg(DARK, radius))

def kpi_strip(p, x, y, w, items, my):
    """Dark strip of cards on desktop; on the phone a dark block of 2 x n cards from y=my. Returns next phone y."""
    rows = (len(items) + 1) // 2
    p.m(0, my, MW, rows * 58 + 8); dark_base(p, x, y, w, 58)
    cw = (w - 16) // len(items)
    for i, (m, l, c) in enumerate(items):
        p.m(6 + (i % 2) * 154, my + 4 + (i // 2) * 58, 150, 54, objects=mcard_obj(14, 8))
        card(p, x + 8 + i * cw, y + 3, cw - 4, 52, m, l, c, 15, DARK_TXT, True, 8)
    return my + rows * 58 + 16

pages = []
# ====================================================== PAGE 1 — Overview
p = Page('overview', 'Overview'); pages.append(p.name)
y = header(p, 'Condenser Demand Outlook', 'Client-brand condensers  ·  354 parts in 135 car families  ·  forecast = run-rate x lifecycle curve (model age)', 'Overview')
# dark highlight card (desktop 372,96 440x262) -> phone block y..y+250
p.m(0, y, MW, 250); dark_base(p, 372, 96, 440, 262)
p.m(8, y + 6, 240, 40, objects=gen([{'textRuns': [run('FY27-28  ·  Apr 2027 - Mar 2028', 8, DARK_TXT)]}]))
text(p, 372, 98, 360, 52, [{'textRuns': [run('FY27-28  ·  Apr 2027 - Mar 2028', 9, DARK_TXT)]},
                            {'textRuns': [run('Base forecast, all condenser codes', 9, DARK_TXT)]}], pad=(10, 18))
p.m(8, y + 36, 170, 70, objects=mcard_obj(28))
card(p, 380, 138, 220, 86, 'FY27-28 Forecast', 'pieces', '#FFFFFF', 34, DARK_TXT, True)
p.m(176, y + 44, 140, 56, objects=mcard_obj(14))
card(p, 600, 150, 200, 60, 'FY27-28 vs FY26-27', 'vs FY26-27 outlook', RED, 15, DARK_TXT, True)
mini = [('FY25-26 Actual', 'FY25-26 actual'), ('FY26-27 Outlook', 'FY26-27 outlook'), ('FY28-29 Forecast', 'FY28-29'), ('Order Now', 'order by 31 Dec')]
for i, (m_, l) in enumerate(mini):
    p.m(4 + (i % 2) * 156, y + 110 + (i // 2) * 52, 152, 50, objects=mcard_obj(14))
    card(p, 384 + i * 104, 228, 102, 60, m_, l, YEL if m_ == 'Order Now' else '#FFFFFF', 13, DARK_TXT, True, 8)
text(p, 390, 292, 404, 4, [{'textRuns': [run(' ', 1)]}], vco={**bg(DARK_LINE, 0)})
p.m(4, y + 214, 152, 34, objects=mcard_obj(12, 7))
card(p, 384, 298, 200, 54, 'Parts With Demand', 'parts with forecast demand', YEL, 14, DARK_TXT, True, 8)
p.m(160, y + 214, 156, 34, objects=mcard_obj(12, 7))
card(p, 592, 298, 200, 54, 'Families With Demand', 'car families with demand', YEL, 14, DARK_TXT, True, 8)
y += 258
# top 10 families
p.m(0, y, MW, 270)
p.add('clusteredBarChart', 828, 96, 436, 262,
      roles={'Category': [C('Family', 'Family')], 'Y': [(M('FY27-28 Top 10 Families'), 'FY27-28 forecast')]},
      title='Top 10 car families  ·  FY27-28 (pcs)', sort=[(M('FY27-28 Top 10 Families'), 'Descending')],
      objects={'dataPoint': [{'properties': {'fill': col(YEL)}}], 'labels': [{'properties': {'show': lit(True), 'color': col(INK), 'fontSize': lit(8), 'labelDisplayUnits': lit(1)}}],
               'valueAxis': [{'properties': {'show': lit(False)}}], 'categoryAxis': [{'properties': {'labelColor': col(INK), 'fontSize': lit(8)}}]},
      vco=bg(CARD, 18, LINE))
y += 278
# annual demand
p.m(0, y, MW, 260)
p.add('columnChart', 372, 370, 560, 334,
      roles={'Category': [C('FY', 'FY')], 'Y': [(M('Actual Pcs'), 'Actual'), (M('Forecast Pcs'), 'Forecast')]},
      title='Annual demand  ·  actual vs forecast (pcs)', sort=[(C('FY', 'FY'), 'Ascending')],
      objects={'dataPoint': series([('Actual Pcs', YEL), ('Forecast Pcs', GREY_L)]), 'legend': legend_top(),
               'labels': [{'properties': {'show': lit(False)}}], **axes()},
      vco=bg(CARD, 18, LINE))
y += 268
card(p, 386, 402, 220, 60, 'FY26-27 Outlook', 'FY26-27 outlook (Apr-Oct actual + forecast)', INK, 20, MUTED, True, 8)
# family register
p.m(0, y, MW, 420)
table(p, 16, 96, 340, 608,
      [C('Family', 'Family'), (M('FY27-28 Forecast'), 'FY27-28'), (M('% of Peak Now (Family)'), '% of peak now')],
      'Family register', sort=[(M('FY27-28 Forecast'), 'Descending')],
      extra_obj={'columnFormatting': [databar('% of Peak Now (Family)')]})
y += 428
p.m(0, y, MW, 200)
p.add('clusteredBarChart', 944, 370, 320, 196,
      roles={'Category': [C('Family', 'Lifecycle Group')], 'Y': [(M('FY26-27 Outlook'), 'FY26-27'), (M('FY27-28 Forecast'), 'FY27-28')]},
      title='Where demand sits', sort=[(C('Family', 'Lifecycle Group'), 'Ascending')],
      objects={'dataPoint': series([('FY26-27 Outlook', INK), ('FY27-28 Forecast', YEL)]), 'legend': legend_top(),
               'labels': [{'properties': {'show': lit(False)}}], 'valueAxis': [{'properties': {'show': lit(False)}}],
               'categoryAxis': [{'properties': {'labelColor': col(INK), 'fontSize': lit(8)}}]},
      vco=bg(CARD, 18, LINE))
y += 208
p.m(0, y, MW, 150)
bullets(p, 944, 578, 320, 126, 'Key messages', [
    'FY26-27 running ~35% above last year (Apr-Oct).',
    'FY27-28 dips ~14% as Gen2-era families run down.',
    'Order ~8,300 pcs by 31 Dec for the Apr-Jun 27 peak.',
    'Buy A-class parts at the High band before Feb-Jun.'], size=9)

# ====================================================== PAGE 2 — Quarterly order plan (lead time)
p = Page('orderplan', 'Order plan'); pages.append(p.name)
y = header(p, 'Quarterly Order Plan', '6-month lead time: what you order this quarter arrives two quarters later. Gross qty, before stock and open POs.', 'Order plan')
y = kpi_strip(p, 640, 98, 624, [('Order Now', 'place this quarter (base)', '#FFFFFF'), ('Order Now With Safety', 'this quarter, with safety', YEL),
                                ('Order Next Quarter', 'next quarter (base)', '#FFFFFF'), ('Past Due Demand', 'Nov-Mar demand (from stock)', FAINT)], y)
for i, (f, t) in enumerate([(C('Part', 'Part No'), 'Part no'), (C('Part', 'ABC'), 'ABC class'), (C('Family', 'Stage'), 'Stocking stage')]):
    if i < 2: p.m(i * 162, y, 158, 52)
    slicer(p, 16 + i * 206, 98, 196, 58, f, t, search=(i == 0))
y += 60
p.m(0, y, MW, 340)
table(p, 848, 410, 416, 294,
      [C('Part', 'Part No'), C('Part', 'ABC'), (M('Order Now'), 'This qtr'), (M('Order Now With Safety'), 'With safety'),
       (M('Order Next Quarter'), 'Next qtr'), (M('Past Due Demand'), 'Nov-Mar dem.')],
      'Order now  ·  by part', sort=[(M('Order Now'), 'Descending')],
      extra_obj={'total': [{'properties': {'totals': lit(True)}}], 'columnFormatting': [databar('Order Now', YEL_L)]})
y += 348
p.m(0, y, MW, 250)
p.add('clusteredColumnChart', 16, 168, 820, 230,
      roles={'Category': [C('Month', 'Quarter Period')], 'Y': [(M('Order Qty Base'), 'Order placed'), (M('Needed In Period'), 'Needed (arrives)')]},
      title='When to order vs when it is needed  ·  pcs by quarter', sort=[(C('Month', 'Quarter Period'), 'Ascending')],
      objects={'dataPoint': series([('Order Qty Base', INK), ('Needed In Period', YEL)]), 'legend': legend_top(),
               'labels': [{'properties': {'show': lit(True), 'fontSize': lit(7), 'color': col(MUTED), 'labelDisplayUnits': lit(1)}}], **axes()},
      vco=bg(CARD, 18, LINE))
y += 258
paras = [{'textRuns': [run('Order timing', 11, '#FFFFFF', True, 'Segoe UI Semibold')]},
         {'textRuns': [run('6-month lead time  ·  order quarter = need quarter - 2', 8, DARK_TXT)]}]
for o, a, note in [('Oct-Dec 26', 'Apr-Jun 27', '  peak season'), ('Jan-Mar 27', 'Jul-Sep 27', ''), ('Apr-Jun 27', 'Oct-Dec 27', ''), ('Jul-Sep 27', 'Jan-Mar 28', '')]:
    paras.append({'textRuns': [run('Order ' + o, 10, '#FFFFFF', True), run('   →   ', 10, YEL, True), run('arrives ' + a, 10, '#FFFFFF'), run(note, 9, YEL, True)]})
paras.append({'textRuns': [run('Nov 26 - Mar 27 demand is inside the lead time: cover it from stock on hand, open POs or spot buys.', 8.5, DARK_TXT)]})
p.m(0, y, MW, 190)
text(p, 848, 168, 416, 230, paras, vco=bg(DARK, 22), pad=(14, 18))
y += 198
p.m(0, y, MW, 380)
p.add('pivotTable', 16, 410, 820, 294,
      roles={'Rows': [(C('Part', 'Part Label'), 'Part')], 'Columns': [(C('Month', 'Quarter Period'), 'Order quarter')],
             'Values': [(M('Order Qty Open'), 'Order qty')]},
      title='Order quantity by part and order quarter  ·  base, rounded up', sort=[(M('Order Qty Open'), 'Descending')],
      objects={'columnHeaders': [{'properties': {'fontColor': col(MUTED), 'backColor': col(CARD), 'fontSize': lit(9)}}],
               'rowHeaders': [{'properties': {'fontColor': col(INK), 'backColor': col(CARD), 'fontSize': lit(9)}}],
               'values': [{'properties': {'fontColorPrimary': col(INK), 'backColorPrimary': col(CARD), 'backColorSecondary': col(CARD), 'fontSize': lit(9)}}],
               'grid': [{'properties': {'gridHorizontal': lit(True), 'gridHorizontalColor': col(LINE), 'gridVertical': lit(False), 'rowPadding': lit(4)}}],
               'subTotals': [{'properties': {'rowSubtotals': lit(True), 'columnSubtotals': lit(True)}}]},
      vco=bg(CARD, 18, LINE))

# ====================================================== PAGE 3 — Part explorer (one part, full story)
p = Page('partexplorer', 'Part explorer'); pages.append(p.name)
y = header(p, 'Part Explorer', 'Pick one part: its sales history, forecast, and when and how much to order it.', 'Part explorer')
p.m(0, y, MW, 54)
slicer(p, 16, 98, 400, 58, C('Part', 'Part Label'), 'Pick a part (type to search)', single=True, search=True)
y += 60
p.m(0, y, MW, 60, objects={'labels': [{'properties': {'fontSize': lit(8)}}]})
p.add('card', 428, 98, 836, 58, roles={'Values': [(M('Selected Part Info'), 'Part')]},
      objects={'labels': [{'properties': {'color': col(INK), 'fontSize': lit(12)}}], 'categoryLabels': [{'properties': {'show': lit(False)}}]},
      vco={**bg(CARD, 18, LINE), 'title': OFF()})
y += 66
y = kpi_strip(p, 16, 168, 1248, [('Lifetime Actual', 'lifetime pcs (2009-26)', '#FFFFFF'), ('FY25-26 Actual', 'FY25-26 actual', '#FFFFFF'),
                                 ('FY26-27 Outlook', 'FY26-27 outlook', '#FFFFFF'), ('FY27-28 Forecast', 'FY27-28 base', YEL),
                                 ('Order Now', 'order this quarter', YEL), ('Order Now With Safety', 'with safety', YEL)], y)
p.m(0, y, MW, 250)
p.add('columnChart', 16, 238, 620, 230,
      roles={'Category': [C('FY', 'FY')], 'Y': [(M('Actual Pcs'), 'Actual'), (M('Forecast Pcs'), 'Forecast')]},
      title='Sales history and forecast by FY (pcs)', sort=[(C('FY', 'FY'), 'Ascending')],
      objects={'dataPoint': series([('Actual Pcs', YEL), ('Forecast Pcs', GREY_L)]), 'legend': legend_top(),
               'labels': [{'properties': {'show': lit(False)}}], **axes()},
      vco=bg(CARD, 18, LINE))
y += 258
p.m(0, y, MW, 250)
p.add('clusteredColumnChart', 648, 238, 616, 230,
      roles={'Category': [C('Month', 'Quarter Period')], 'Y': [(M('Order Qty Base'), 'Order placed'), (M('Needed In Period'), 'Needed (arrives)')]},
      title='When to order vs when needed  ·  by quarter', sort=[(C('Month', 'Quarter Period'), 'Ascending')],
      objects={'dataPoint': series([('Order Qty Base', INK), ('Needed In Period', YEL)]), 'legend': legend_top(),
               'labels': [{'properties': {'show': lit(True), 'fontSize': lit(7), 'color': col(MUTED), 'labelDisplayUnits': lit(1)}}], **axes()},
      vco=bg(CARD, 18, LINE))
y += 258
p.m(0, y, MW, 300)
table(p, 16, 480, 620, 224, [C('Month', 'Quarter Period'), (M('Needed In Period'), 'Needed (base)'), (M('Order Qty'), 'Order in this qtr'),
                             (M('Order Qty With Safety'), 'Order with safety')],
      'Quarter by quarter  ·  need vs order', sort=[(C('Month', 'Quarter Period'), 'Ascending')],
      extra_obj={'total': [{'properties': {'totals': lit(True)}}]})
y += 308
p.m(0, y, MW, 230)
table(p, 648, 480, 616, 224, [C('Family', 'Family'), C('Family', 'Launch Year'), C('Family', 'Model Age Now'), C('Family', 'Stage'),
                              C('Family', 'Peak FY'), (M('FY27-28 Forecast'), 'FY27-28 (selection)')],
      'Car family and lifecycle stage', sort=[(C('Family', 'Family'), 'Ascending')])

# ====================================================== PAGE 4 — Buy plan (monthly)
p = Page('buyplan', 'Buy plan'); pages.append(p.name)
y = header(p, 'Monthly Buy Plan', 'Demand by part and month, Nov 2026 - Mar 2029, with planning band. Net off stock on hand and open POs before ordering.', 'Buy plan')
y = kpi_strip(p, 840, 98, 424, [('Peak Season 2027 Base', 'Feb-Jun 27 base', '#FFFFFF'), ('Peak Season 2027 High', 'Feb-Jun 27 high', YEL),
                                ('Parts With Demand', 'parts', '#FFFFFF')], y)
sw = 196
for i, (f, t) in enumerate([(C('Part', 'Part No'), 'Part no'), (C('Part', 'ABC'), 'ABC class'), (C('Family', 'Lifecycle Group'), 'Lifecycle group'),
                            (C('Family', 'Stage'), 'Stocking stage')]):
    if i < 2: p.m(i * 162, y, 158, 52)
    slicer(p, 16 + i * (sw + 10), 98, sw, 58, f, t, search=(i == 0))
y += 60
cw = 300
for i, (m_, l) in enumerate([('FY26-27 Nov-Mar Forecast', 'Nov 26 - Mar 27 remaining'), ('Next 12 Months Base', 'Next 12 months (base)'),
                             ('Next 12 Months High', 'Next 12 months (high)'), ('FY27-28 Forecast', 'FY27-28 base')]):
    p.m((i % 2) * 162, y + (i // 2) * 64, 158, 60, objects=mcard_obj(16))
    card(p, 16 + i * (cw + 16), 166, cw, 66, m_, l, INK, 22)
y += 136
p.m(0, y, MW, 230)
p.add('lineChart', 16, 242, 1248, 188,
      roles={'Category': [C('Month', 'Month Label')], 'Y': [(M('Forecast High'), 'High'), (M('Forecast Pcs'), 'Base'), (M('Forecast Low'), 'Low')]},
      title='Monthly demand with planning band (pcs)', sort=[(C('Month', 'Month Label'), 'Ascending')],
      objects={'dataPoint': series([('Forecast High', YEL), ('Forecast Pcs', INK), ('Forecast Low', FAINT)]), 'legend': legend_top(),
               'lineStyles': [{'properties': {'strokeWidth': lit(3)}}], **axes()},
      vco=bg(CARD, 18, LINE))
y += 238
p.m(0, y, MW, 380)
table(p, 16, 442, 1248, 262,
      [C('Part', 'Part No'), C('Part', 'Part Name'), C('Part', 'Family'), C('Part', 'ABC'), C('Family', 'Stage'),
       (M('FY25-26 Actual'), 'FY25-26 actual'), (M('FY26-27 Apr-Oct Actual'), 'FY26-27 Apr-Oct'), (M('FY26-27 Nov-Mar Forecast'), 'Nov-Mar fcst'),
       (M('Peak Season 2027 Base'), 'Feb-Jun 27 base'), (M('Peak Season 2027 High'), 'Feb-Jun 27 high'),
       (M('FY27-28 Forecast'), 'FY27-28 base'), (M('FY27-28 High'), 'FY27-28 high')],
      'Part-level buy table  ·  sorted by FY27-28 base', sort=[(M('FY27-28 Forecast'), 'Descending')],
      extra_obj={'total': [{'properties': {'totals': lit(True)}}], 'columnFormatting': [databar('FY27-28 Forecast')]})

# ====================================================== PAGE 5 — Lifecycle & stocking stage
p = Page('lifecycle', 'Lifecycle'); pages.append(p.name)
y = header(p, 'Lifecycle & Stocking Stage', 'Model age = FY minus India launch year. First sale ~yr 3, 50% of peak ~yr 5, peak ~yr 9, below 30% of peak ~yr 14.', 'Lifecycle')
p.m(0, y, MW, 240)
p.add('lineChart', 16, 98, 600, 246,
      roles={'Category': [C('Lifecycle Curve', 'Age')], 'Y': [(M('Curve Median Index'), 'Median index'), (M('Curve Smoothed Index'), 'Smoothed (used in forecast)')]},
      title='Lifecycle curve  ·  sales index by model age (peak = 100)',
      objects={'dataPoint': series([('Curve Median Index', FAINT), ('Curve Smoothed Index', YEL)]), 'legend': legend_top(),
               'lineStyles': [{'properties': {'strokeWidth': lit(3)}}], **axes(),
               'categoryAxis': [{'properties': {'axisType': lit('Categorical'), 'labelColor': col(MUTED), 'fontSize': lit(8)}}]},
      vco=bg(CARD, 18, LINE))
y += 248
paras = [{'textRuns': [run('Stocking rule', 11, '#FFFFFF', True, 'Segoe UI Semibold')]}, {'textRuns': [run('by model age (years)', 8, DARK_TXT)]}]
for a, s_ in [('0-2', 'Do not stock'), ('3', 'First small stock'), ('4-6', 'Ramp up'), ('8-12', 'Peak stock'), ('14+', 'Run down'), ('7, 13', 'Transition')]:
    paras.append({'textRuns': [run(f'{a:<6}', 10, YEL, True), run('   ' + s_, 10, '#FFFFFF')]})
paras.append({'textRuns': [run('Run down also 4 yrs after OEM end', 8, DARK_TXT)]})
p.m(0, y, MW, 200)
text(p, 1020, 98, 244, 246, paras, vco=bg(DARK, 22), pad=(14, 16))
y += 208
p.m(0, y, MW, 220)
p.add('columnChart', 628, 98, 380, 246,
      roles={'Category': [C('Seasonality', 'Month')], 'Y': [(M('Season Share'), 'Share of FY')]},
      title='Seasonality  ·  share of FY sales', sort=[(C('Seasonality', 'Month'), 'Ascending')],
      objects={'dataPoint': [{'properties': {'fill': col(YEL)}}], 'labels': [{'properties': {'show': lit(True), 'color': col(INK), 'fontSize': lit(8)}}],
               'valueAxis': [{'properties': {'show': lit(False)}}], 'categoryAxis': [{'properties': {'labelColor': col(MUTED), 'fontSize': lit(8)}}]},
      vco=bg(CARD, 18, LINE))
y += 228
for i, (f, t) in enumerate([(C('Family', 'Status'), 'Production status'), (C('Family', 'Stage'), 'Stocking stage'),
                            (C('Family', 'Forecast Clock'), 'Forecast clock'), (C('Family', 'Run-down Trigger'), 'Run-down trigger met')]):
    if i < 2: p.m(i * 162, y, 158, 52)
    slicer(p, 16 + i * 318, 356, 302, 56, f, t)
y += 60
p.m(0, y, MW, 420)
table(p, 16, 420, 1248, 284,
      [C('Family', 'Family'), C('Family', 'Lifecycle Group'), C('Family', 'Launch Year'), C('Family', 'OEM End Year'), C('Family', 'Model Age Now'),
       C('Family', 'Stage'), C('Family', 'Peak FY'), C('Family', 'Peak Pcs'), (M('% of Peak Now (Family)'), '% of peak now'),
       (M('FY26-27 Outlook'), 'FY26-27 outlook'), (M('FY27-28 Forecast'), 'FY27-28 base'), (M('Family Change FY27-28'), 'Change'),
       (M('FY28-29 Forecast'), 'FY28-29 base')],
      'Car families  ·  stage and outlook', sort=[(M('FY27-28 Forecast'), 'Descending')],
      extra_obj={'columnFormatting': [databar('% of Peak Now (Family)')]})

# ====================================================== PAGE 6 — Method & data checks
p = Page('method', 'Method'); pages.append(p.name)
y = header(p, 'Method, Accuracy & Data Checks', 'How the numbers are built, how accurate the method has been, and what still needs client confirmation.', 'Method')
y = kpi_strip(p, 16, 98, 620, [('Lifetime Pcs Check', 'lifetime pcs (BigQuery)', YEL), ('Parts In Model', 'parts', '#FFFFFF'),
                               ('Families In Model', 'car families', '#FFFFFF'), ('Parts With Demand', 'with demand', '#FFFFFF')], y)
p.m(0, y, MW, 60, objects={'labels': [{'properties': {'fontSize': lit(12)}}]})
p.add('card', 648, 98, 616, 58, roles={'Values': [(M('Reconciliation Status'), 'Reconciliation')]},
      objects={'labels': [{'properties': {'color': col(GREEN), 'fontSize': lit(15)}}],
               'categoryLabels': [{'properties': {'show': lit(True), 'color': col(MUTED), 'fontSize': lit(9)}}]},
      vco={**bg(CARD, 18, LINE), 'title': OFF()})
y += 68
p.m(0, y, MW, 560)
bullets(p, 16, 168, 720, 536, 'Forecast method', [
    'Data: BigQuery condenser_pilot.sales_by_product_fy (24 Nov 2026) - 354 parts, Apr 2009 - Oct 2026, 337,777.5 pcs, all 75 code decisions applied.',
    'Families: 125 parts from the lifecycle workbook (49 ended families); 229 parts mapped by fitment to 86 more families. Years marked "knowledge - verify" need confirmation.',
    'Run-rate anchor = 50% x FY26-27 annualised (Apr-Oct / 0.69) + 25% FY25-26 + 25% FY24-25. The FY22-23 spike (open item A) is not in the anchor.',
    'Lifecycle clock: anchor x curve(model age + k) / curve(model age). Curve = median of 19 ended families, 3-yr smoothed, -15%/yr after age 19, launch ramp capped at x2/yr.',
    'Run-rate clock (held flat): evergreen nameplates in production since 2010 or earlier (Bolero, Scorpio, Eeco, Fortuner, mHawk), premium imports, CVs and machines.',
    'Family forecast split to parts by FY25-26 + FY26-27 YTD mix, then to months by condenser seasonality (median FY22-23 to FY25-26).',
    'Order plan: order month = need month - lead time (6 months, parameter LeadTimeMonths); quantities rounded up per part.',
    'Low/High band = backtest WAPE for the family volume tier (40-59%): a part-level planning band. Portfolio error was about 30-35%.',
    'Open: stock on hand and open POs not in the model (buy qty = demand - stock - open POs); confirm "knowledge - verify" years and multi-fit codes; client items A, C, E, F.'])
y += 568
p.m(0, y, MW, 230)
table(p, 748, 168, 516, 240, [C('Forecast Accuracy', 'Horizon'), C('Forecast Accuracy', 'Volume Tier'), (M('Avg WAPE'), 'WAPE'), (M('Avg Bias'), 'Bias')],
      'Backtest accuracy  ·  lower WAPE = better')
y += 238
p.m(0, y, MW, 300)
table(p, 748, 420, 516, 284, [C('Family', 'Family'), C('Family', 'Launch Year'), C('Family', 'OEM End Year'), (M('Years To Confirm'), 'Source')],
      'Launch / end years to confirm with client', sort=[(C('Family', 'Family'), 'Ascending')])

# ====================================================== pages.json, theme, report.json
json.dump({'$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json',
           'pageOrder': pages, 'activePageName': pages[0]}, open(f'{D}/pages/pages.json', 'w'), indent=2)
theme = {
 'name': 'Condenser Formwork',
 'dataColors': [YEL, INK, GREY, GREY_L, RED, GREEN, '#6B6A66', YEL_L],
 'background': CARD, 'foreground': INK, 'tableAccent': YEL, 'good': GREEN, 'bad': RED, 'neutral': YEL,
 'textClasses': {'label': {'fontFace': 'Segoe UI', 'color': '#3A3A37', 'fontSize': 9},
                 'title': {'fontFace': 'Segoe UI Semibold', 'color': INK, 'fontSize': 11},
                 'callout': {'fontFace': 'Segoe UI Semibold', 'color': INK, 'fontSize': 22},
                 'header': {'fontFace': 'Segoe UI Semibold', 'color': INK, 'fontSize': 12}},
 'visualStyles': {
  '*': {'*': {
     'background': [{'show': True, 'color': {'solid': {'color': CARD}}, 'transparency': 0}],
     'border': [{'show': True, 'color': {'solid': {'color': LINE}}, 'radius': 18}],
     'dropShadow': [{'show': False}],
     'title': [{'show': True, 'fontColor': {'solid': {'color': INK}}, 'fontSize': 11, 'fontFamily': 'Segoe UI Semibold'}],
     'subTitle': [{'show': False}],
     'padding': [{'top': 10, 'bottom': 10, 'left': 14, 'right': 14}],
     'visualHeader': [{'show': False}]}},
  'pageNavigator': {'*': {
     'shape': [{'$id': 'default', 'tileShape': 'rectangleRounded', 'roundEdge': 14}],
     'fill': [{'show': True}, {'$id': 'default', 'fillColor': {'solid': {'color': CARD}}, 'transparency': 0},
              {'$id': 'hover', 'fillColor': {'solid': {'color': '#E9E8E3'}}, 'transparency': 0},
              {'$id': 'selected', 'fillColor': {'solid': {'color': INK}}, 'transparency': 0}],
     'text': [{'show': True}, {'$id': 'default', 'fontColor': {'solid': {'color': MUTED}}, 'fontSize': 9, 'horizontalAlignment': 'center'},
              {'$id': 'selected', 'fontColor': {'solid': {'color': YEL}}, 'fontSize': 9, 'bold': True}],
     'outline': [{'show': True}, {'$id': 'default', 'lineColor': {'solid': {'color': LINE}}, 'weight': 1, 'transparency': 0},
                 {'$id': 'selected', 'lineColor': {'solid': {'color': INK}}, 'weight': 1, 'transparency': 0}],
     'background': [{'show': False}], 'border': [{'show': False}], 'dropShadow': [{'show': False}],
     'title': [{'show': False}], 'visualHeader': [{'show': False}], 'padding': [{'top': 0, 'bottom': 0, 'left': 0, 'right': 0}]}},
  'page': {'*': {'background': [{'color': {'solid': {'color': CANVAS}}, 'transparency': 0}],
                 'outspace': [{'color': {'solid': {'color': CANVAS}}, 'transparency': 0}]}},
 }}
json.dump(theme, open(f'{R}/StaticResources/RegisteredResources/CondenserTheme.json', 'w'), indent=2)
rep = json.load(open('/mnt/user-data/uploads/Analysis/Condensers Power BI.Report/definition/report.json'))
rep['themeCollection']['customTheme'] = {'name': 'CondenserTheme.json',
    'reportVersionAtImport': rep['themeCollection']['baseTheme']['reportVersionAtImport'], 'type': 'RegisteredResources'}
rep['resourcePackages'] = [rp for rp in rep['resourcePackages'] if rp['type'] != 'RegisteredResources'] + [
    {'name': 'RegisteredResources', 'type': 'RegisteredResources',
     'items': [{'name': 'CondenserTheme.json', 'path': 'CondenserTheme.json', 'type': 'CustomTheme'}]}]
json.dump(rep, open(f'{D}/report.json', 'w'), indent=2)
print(pages, sum(len(os.listdir(f'{D}/pages/{p}/visuals')) for p in pages), 'visuals')
