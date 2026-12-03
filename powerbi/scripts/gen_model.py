"""Generate TMDL semantic model for Condensers Power BI."""
import uuid, os, textwrap
ROOT = '/mnt/user-data/outputs/pbip/Condensers Power BI.SemanticModel/definition'
os.makedirs(f'{ROOT}/tables', exist_ok=True)
G = lambda: str(uuid.uuid4())
DATA_DIR = r'C:\path\to\condenser-forecast\data' + '\\'

def q(n):  # TMDL name quoting
    return n if n.replace('_', '').isalnum() and not n[0].isdigit() else "'" + n.replace("'", "''") + "'"

def mtype(t):
    return {'string': 'type text', 'int64': 'Int64.Type', 'double': 'type number', 'dateTime': 'type date'}[t]

def csv_m(fname, cols, extra=None):
    """extra: list of (step_name, expression) appended after Typed; only CSV columns are typed here."""
    cols = [c for c in cols if not (len(c) > 2 and c[2].get('derived'))]
    types = ', '.join('{"%s", %s}' % (c, mtype(t)) for c, t, *_ in cols)
    lines = [
        'let',
        f'    Source = Csv.Document(File.Contents(DataFolder & "{fname}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        '    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),',
        '    Blanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),',
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")' + (',' if extra else ''),]
    for i, (nm, ex) in enumerate(extra or []):
        lines.append(f'    {nm} = {ex}' + (',' if i < len(extra) - 1 else ''))
    lines += ['in', '    ' + (extra[-1][0] if extra else 'Typed')]
    return lines

def table(name, cols, m_lines, measures=(), hidden_table=False, desc=None):
    out = [f'table {q(name)}']
    if desc: out.insert(0, f'/// {desc}')
    if hidden_table: out.append('\tisHidden')
    out.append(f'\tlineageTag: {G()}')
    out.append('')
    for mname, expr, fmt, folder, mdesc in measures:
        if mdesc: out.append(f'\t/// {mdesc}')
        out.append(f'\tmeasure {q(mname)} = {expr}')
        if fmt: out.append(f'\t\tformatString: {fmt}')
        if folder: out.append(f'\t\tdisplayFolder: {folder}')
        out.append(f'\t\tlineageTag: {G()}')
        out.append('')
    for c in cols:
        cname, dtype = c[0], c[1]
        opts = c[2] if len(c) > 2 else {}
        out.append(f'\tcolumn {q(cname)}')
        out.append(f'\t\tdataType: {dtype}')
        if opts.get('fmt'): out.append(f'\t\tformatString: {opts["fmt"]}')
        if opts.get('hidden'): out.append('\t\tisHidden')
        out.append(f'\t\tlineageTag: {G()}')
        out.append(f'\t\tsummarizeBy: {opts.get("sum", "none")}')
        out.append(f'\t\tsourceColumn: {cname}')
        if opts.get('sortBy'): out.append(f'\t\tsortByColumn: {q(opts["sortBy"])}')
        out.append('')
        out.append('\t\tannotation SummarizationSetBy = User')
        out.append('')
    out.append(f'\tpartition {q(name)} = m')
    out.append('\t\tmode: import')
    out.append('\t\tsource =')
    out += ['\t\t\t\t' + l for l in m_lines]
    out.append('')
    out.append('\tannotation PBI_ResultType = Table')
    out.append('')
    open(f'{ROOT}/tables/{name}.tmdl', 'w', encoding='utf-8').write('\n'.join(out) + '\n')

N0, N1, P1 = '#,0', '#,0.0', '0.0%'
# ---------------- dimension / fact tables
part_cols = [('Part No', 'string'), ('Part Name', 'string'), ('Grade', 'string'), ('Catalogue Status', 'string'), ('Fits', 'string'),
             ('Family', 'string'), ('First Sale', 'dateTime', {'fmt': 'mmm yyyy'}), ('Last Sale', 'dateTime', {'fmt': 'mmm yyyy'}),
             ('Lifetime Pcs', 'double', {'fmt': N0, 'sum': 'sum'}), ('Family Mix', 'double', {'fmt': P1}), ('ABC', 'string'),
             ('Part Label', 'string', {'derived': True})]
table('Part', part_cols, csv_m('dim_part.csv', part_cols, [('Label', 'Table.AddColumn(Typed, "Part Label", each [Part No] & "  ·  " & [Part Name], type text)')]), desc='One row per condenser part number (354). Family Mix = share of the family in FY25-26 + FY26-27 YTD, used to split the family forecast.')

fam_cols = [('Family', 'string'), ('Lifecycle Group', 'string'), ('Status', 'string'), ('Forecast Clock', 'string'),
            ('Launch Year', 'int64', {'fmt': '0'}), ('OEM End Year', 'int64', {'fmt': '0'}), ('Model Age Now', 'int64', {'fmt': '0'}),
            ('Stage', 'string'), ('Run-down Trigger', 'string'), ('Peak FY', 'string'), ('Peak Pcs', 'double', {'fmt': N0}),
            ('Avg Pcs FY23-26', 'double', {'fmt': N0}), ('% of Peak Now', 'double', {'fmt': '0%'}), ('Run-rate Anchor', 'double', {'fmt': N0}),
            ('In Lifecycle Study', 'string'), ('Years Source', 'string'), ('OEM End Source', 'string')]
table('Family', fam_cols, csv_m('dim_family.csv', fam_cols), desc='Car family (135). Launch/OEM end years: lifecycle workbook, or "knowledge - verify".')

sales_cols = [('Part No', 'string'), ('FY Start', 'int64', {'fmt': '0', 'hidden': True}), ('Pcs', 'double', {'fmt': N1, 'sum': 'sum'})]
table('Sales FY', sales_cols, csv_m('fact_sales_fy.csv', sales_cols), desc='Actual pieces by part and FY (Apr-Mar). FY26-27 = Apr-Oct 2026 only. Source: BigQuery condenser_pilot.sales_by_product_fy, 24 Nov 2026.')

fc_cols = [('Part No', 'string'), ('Month', 'dateTime', {'fmt': 'mmm yyyy'}), ('FY Start', 'int64', {'fmt': '0', 'hidden': True}),
           ('Base', 'double', {'fmt': N1, 'sum': 'sum'}), ('Low', 'double', {'fmt': N1, 'sum': 'sum'}), ('High', 'double', {'fmt': N1, 'sum': 'sum'}),
           ('Order Month', 'dateTime', {'fmt': 'mmm yyyy', 'derived': True}), ('Order Status', 'string', {'derived': True})]
fc_extra = [
    ('OrderMonth', 'Table.AddColumn(Typed, "Order Month", each Date.AddMonths([Month], -LeadTimeMonths), type date)'),
    ('ThisQuarter', 'Date.StartOfQuarter(Date.From(DateTime.LocalNow()))'),
    ('Status', 'Table.AddColumn(OrderMonth, "Order Status", each if [Order Month] < ThisQuarter then "1 Past due - should already be on order" '
               'else if [Order Month] < Date.AddMonths(ThisQuarter, 3) then "2 Place now (this quarter)" '
               'else if [Order Month] < Date.AddMonths(ThisQuarter, 6) then "3 Next quarter" else "4 Later", type text)')]
table('Forecast', fc_cols, csv_m('fact_forecast_month.csv', fc_cols, fc_extra), desc='Monthly forecast Nov 2026 - Mar 2029 by part: base and low/high planning band.')

cv_cols = [('Age', 'int64', {'fmt': '0'}), ('Median Index', 'double', {'fmt': N0}), ('Cars', 'double', {'fmt': N0}), ('Smoothed Index', 'double', {'fmt': N1})]
table('Lifecycle Curve', cv_cols, csv_m('lifecycle_curve.csv', cv_cols), desc='Median sales index (peak year = 100) by model age, 19 ended families with known first sale; 3-yr smoothed version drives the forecast.')

se_cols = [('FY Month No', 'int64', {'fmt': '0', 'hidden': True}), ('Month', 'string', {'sortBy': 'FY Month No'}), ('Share', 'double', {'fmt': P1})]
table('Seasonality', se_cols, csv_m('seasonality.csv', se_cols), desc='Condenser share of FY sales by month, median FY22-23 to FY25-26 (Busy monthly exports).')

acc_cols = [('Horizon', 'string'), ('Volume Tier', 'string'), ('Tests', 'double', {'fmt': N0}), ('WAPE', 'double', {'fmt': '0%'}), ('Bias', 'double', {'fmt': '+0%;-0%;0%'})]
table('Forecast Accuracy', acc_cols, csv_m('forecast_accuracy.csv', acc_cols), desc='Backtest of the method (origins FY21-22, FY23-24, FY24-25). WAPE by volume tier sets the low/high band.')

fy_m = ['let',
        '    Source = Table.FromList(List.Numbers(2009, 20), Splitter.SplitByNothing(), {"FY Start"}),',
        '    Typed = Table.TransformColumnTypes(Source, {{"FY Start", Int64.Type}}),',
        '    Label = Table.AddColumn(Typed, "FY", each "FY" & Text.End(Text.From([FY Start]), 2) & "-" & Text.End(Text.From([FY Start] + 1), 2), type text),',
        '    PType = Table.AddColumn(Label, "Period Type", each if [FY Start] < 2026 then "Actual" else if [FY Start] = 2026 then "Actual Apr-Oct + forecast" else "Forecast", type text)',
        'in',
        '    PType']
table('FY', [('FY Start', 'int64', {'fmt': '0'}), ('FY', 'string', {'sortBy': 'FY Start'}), ('Period Type', 'string')], fy_m,
      desc='Financial year Apr-Mar, FY09-10 to FY28-29.')

mo_m = ['let',
        '    Dates = List.Transform({0..239}, each Date.AddMonths(#date(2009, 4, 1), _)),',
        '    Source = Table.FromList(Dates, Splitter.SplitByNothing(), {"Month"}),',
        '    Typed = Table.TransformColumnTypes(Source, {{"Month", type date}}),',
        '    FYStart = Table.AddColumn(Typed, "FY Start", each if Date.Month([Month]) >= 4 then Date.Year([Month]) else Date.Year([Month]) - 1, Int64.Type),',
        '    FYMonth = Table.AddColumn(FYStart, "FY Month No", each Number.Mod(Date.Month([Month]) + 8, 12) + 1, Int64.Type),',
        '    Label = Table.AddColumn(FYMonth, "Month Label", each Date.ToText([Month], "MMM-yy", "en-US"), type text),',
        '    Season = Table.AddColumn(Label, "Season", each if List.Contains({2, 3, 4, 5, 6}, Date.Month([Month])) then "Peak (Feb-Jun)" else "Off-season", type text),',
        '    QNo = Table.AddColumn(Season, "FY Quarter", each "Q" & Text.From(Number.IntegerDivide([FY Month No] - 1, 3) + 1), type text),',
        '    QKey = Table.AddColumn(QNo, "Quarter Key", each [FY Start] * 10 + Number.IntegerDivide([FY Month No] - 1, 3) + 1, Int64.Type),',
        '    QLabel = Table.AddColumn(QKey, "Quarter", each [FY Quarter] & " FY" & Text.End(Text.From([FY Start]), 2) & "-" & Text.End(Text.From([FY Start] + 1), 2), type text),',
        '    QPeriod = Table.AddColumn(QLabel, "Quarter Period", each Date.ToText(Date.StartOfQuarter([Month]), "MMM", "en-US") & "-" & Date.ToText(Date.EndOfQuarter([Month]), "MMM yy", "en-US"), type text)',
        'in',
        '    QPeriod']
table('Month', [('Month', 'dateTime', {'fmt': 'mmm yyyy'}), ('FY Start', 'int64', {'fmt': '0', 'hidden': True}), ('FY Month No', 'int64', {'fmt': '0', 'hidden': True}),
                ('Month Label', 'string', {'sortBy': 'Month'}), ('Season', 'string'), ('FY Quarter', 'string'),
                ('Quarter Key', 'int64', {'fmt': '0', 'hidden': True}), ('Quarter', 'string', {'sortBy': 'Quarter Key'}),
                ('Quarter Period', 'string', {'sortBy': 'Quarter Key'})], mo_m, desc='Month calendar Apr 2009 - Mar 2029.')

# ---------------- measures
RF = 'REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month )'
def fyA(y): return f"CALCULATE ( [Actual Pcs], {RF}, FY[FY Start] = {y} )"
def fyF(y, m='[Forecast Pcs]'): return f"CALCULATE ( {m}, {RF}, FY[FY Start] = {y} )"
peak = "Month[Month] >= DATE ( 2027, 2, 1 ), Month[Month] <= DATE ( 2027, 6, 30 )"
nxt = "Month[Month] >= DATE ( 2026, 11, 1 ), Month[Month] <= DATE ( 2027, 10, 31 )"
M = [
 # name, expr, fmt, folder, desc
 ('Actual Pcs', "SUM ( 'Sales FY'[Pcs] )", N0, '1 Actuals', 'Actual pieces sold'),
 ('Forecast Pcs', 'SUM ( Forecast[Base] )', N0, '2 Forecast', 'Base forecast pieces'),
 ('Forecast Low', 'SUM ( Forecast[Low] )', N0, '2 Forecast', 'Low end of planning band'),
 ('Forecast High', 'SUM ( Forecast[High] )', N0, '2 Forecast', 'High end of planning band'),
 ('Actual + Forecast', '[Actual Pcs] + [Forecast Pcs]', N0, '2 Forecast', 'Actual where known plus base forecast (FY26-27 = Apr-Oct actual + Nov-Mar forecast)'),
 ('Plan Low', '[Actual Pcs] + [Forecast Low]', N0, '2 Forecast', None),
 ('Plan High', '[Actual Pcs] + [Forecast High]', N0, '2 Forecast', None),
 ('FY25-26 Actual', fyA(2025), N0, '3 KPIs', None),
 ('FY26-27 Apr-Oct Actual', fyA(2026), N0, '3 KPIs', 'FY26-27 year to date (Apr-Oct 2026)'),
 ('FY26-27 Nov-Mar Forecast', fyF(2026), N0, '3 KPIs', 'Remaining FY26-27 demand, Nov 2026 - Mar 2027'),
 ('FY26-27 Outlook', '[FY26-27 Apr-Oct Actual] + [FY26-27 Nov-Mar Forecast]', N0, '3 KPIs', 'Full-year FY26-27 = YTD actual + Nov-Mar forecast'),
 ('FY27-28 Forecast', fyF(2027), N0, '3 KPIs', None),
 ('FY27-28 Low', fyF(2027, '[Forecast Low]'), N0, '3 KPIs', None),
 ('FY27-28 High', fyF(2027, '[Forecast High]'), N0, '3 KPIs', None),
 ('FY28-29 Forecast', fyF(2028), N0, '3 KPIs', None),
 ('FY26-27 vs FY25-26', 'DIVIDE ( [FY26-27 Outlook], [FY25-26 Actual] ) - 1', '+0.0%;-0.0%;0.0%', '3 KPIs', None),
 ('FY27-28 vs FY26-27', 'DIVIDE ( [FY27-28 Forecast], [FY26-27 Outlook] ) - 1', '+0.0%;-0.0%;0.0%', '3 KPIs', None),
 ('Peak Season 2027 Base', f'CALCULATE ( [Forecast Pcs], {RF}, {peak} )', N0, '4 Buy plan', 'Base demand Feb-Jun 2027 (peak AC season)'),
 ('Peak Season 2027 High', f'CALCULATE ( [Forecast High], {RF}, {peak} )', N0, '4 Buy plan', 'High-band demand Feb-Jun 2027: safe buy level for A items'),
 ('Next 12 Months Base', f'CALCULATE ( [Forecast Pcs], {RF}, {nxt} )', N0, '4 Buy plan', 'Nov 2026 - Oct 2027'),
 ('Next 12 Months High', f'CALCULATE ( [Forecast High], {RF}, {nxt} )', N0, '4 Buy plan', None),
 ('Parts With Demand', f"CALCULATE ( DISTINCTCOUNT ( Forecast[Part No] ), {RF} )", N0, '4 Buy plan', 'Parts with any forecast demand'),
 ('Families With Demand', "COUNTROWS ( FILTER ( VALUES ( Family[Family] ), [FY27-28 Forecast] > 0 ) )", N0, '4 Buy plan', None),
 ('FY27-28 Top 10 Families', "IF ( ISINSCOPE ( Family[Family] ), IF ( RANKX ( ALLSELECTED ( Family[Family] ), [FY27-28 Forecast], , DESC ) <= 10, [FY27-28 Forecast] ) )", N0, '3 KPIs', 'FY27-28 forecast, only for the 10 largest families in the current selection'),
 ('FY27-28 Share', "DIVIDE ( [FY27-28 Forecast], CALCULATE ( [FY27-28 Forecast], REMOVEFILTERS ( Part ), REMOVEFILTERS ( Family ) ) )", '0.0%', '3 KPIs', None),
 ('Family Change FY27-28', "IF ( HASONEVALUE ( Family[Family] ) && [FY26-27 Outlook] > 0, [FY27-28 vs FY26-27] )", '+0%;-0%;0%', '3 KPIs', 'Family-level change, blank when FY26-27 has no volume'),
 ('Years To Confirm', 'VAR s = SELECTEDVALUE ( Family[Years Source] ) RETURN IF ( CONTAINSSTRING ( s, "verify" ) || CONTAINSSTRING ( s, "to confirm" ), s )', None, '6 Checks', 'Shows the source only where launch/end years still need confirmation'),
 ('% of Peak Now (Family)', "IF ( HASONEVALUE ( Family[Family] ), DIVIDE ( DIVIDE ( CALCULATE ( [Actual Pcs], REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month ), FY[FY Start] IN { 2023, 2024, 2025 } ), 3 ), MAX ( Family[Peak Pcs] ) ) )", '0%', '5 Lifecycle', 'Avg FY23-24 to FY25-26 as % of family peak year'),
 ('Curve Median Index', "SUM ( 'Lifecycle Curve'[Median Index] )", N0, '5 Lifecycle', None),
 ('Curve Smoothed Index', "SUM ( 'Lifecycle Curve'[Smoothed Index] )", N0, '5 Lifecycle', 'Index used by the forecast (3-yr centred average)'),
 ('Season Share', 'SUM ( Seasonality[Share] )', '0.0%', '5 Lifecycle', None),
 ('Lifetime Pcs Check', "CALCULATE ( [Actual Pcs], REMOVEFILTERS () )", '#,0.0', '6 Checks', 'Must equal 337,777.5 (BigQuery condenser_pilot total)'),
 ('Reconciliation Status', 'IF ( ABS ( [Lifetime Pcs Check] - 337777.5 ) < 0.01, "Ties to BigQuery: 337,777.5 pcs", "CHECK: total does not tie to 337,777.5" )', None, '6 Checks', None),
 ('Parts In Model', "CALCULATE ( COUNTROWS ( Part ), REMOVEFILTERS () )", N0, '6 Checks', None),
 ('Families In Model', "CALCULATE ( COUNTROWS ( Family ), REMOVEFILTERS () )", N0, '6 Checks', None),
 ('Avg WAPE', 'AVERAGE ( \'Forecast Accuracy\'[WAPE] )', '0%', '6 Checks', None),
 ('Avg Bias', 'AVERAGE ( \'Forecast Accuracy\'[Bias] )', '+0%;-0%;0%', '6 Checks', None),
 ('Order Qty Base', "CALCULATE ( [Forecast Pcs], USERELATIONSHIP ( Forecast[Order Month], Month[Month] ) )", N0, '7 Order plan', 'Pieces to order in the period (order month = need month - lead time), base forecast'),
 ('Order Qty Safe', "CALCULATE ( [Forecast High], USERELATIONSHIP ( Forecast[Order Month], Month[Month] ) )", N0, '7 Order plan', 'Pieces to order, high band (safety)'),
 ('Order Qty', "SUMX ( VALUES ( Part[Part No] ), ROUNDUP ( [Order Qty Base], 0 ) )", N0, '7 Order plan', 'Base order qty rounded up to whole pieces per part'),
 ('Order Qty With Safety', "SUMX ( VALUES ( Part[Part No] ), ROUNDUP ( [Order Qty Safe], 0 ) )", N0, '7 Order plan', 'High-band order qty rounded up per part'),
 ('Order Qty Open', "CALCULATE ( [Order Qty], Forecast[Order Status] <> \"1 Past due - should already be on order\" )", N0, '7 Order plan', 'Order qty for this quarter onwards (past-due quarters blank)'),
 ('Order Now', "CALCULATE ( [Order Qty], REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month ), Forecast[Order Status] = \"2 Place now (this quarter)\" )", N0, '7 Order plan', 'Place this quarter: stock arrives two quarters later'),
 ('Order Now With Safety', "CALCULATE ( [Order Qty With Safety], REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month ), Forecast[Order Status] = \"2 Place now (this quarter)\" )", N0, '7 Order plan', None),
 ('Order Next Quarter', "CALCULATE ( [Order Qty], REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month ), Forecast[Order Status] = \"3 Next quarter\" )", N0, '7 Order plan', None),
 ('Past Due Demand', "CALCULATE ( [Forecast Pcs], REMOVEFILTERS ( FY ), REMOVEFILTERS ( Month ), Forecast[Order Status] = \"1 Past due - should already be on order\" )", N0, '7 Order plan', 'Demand too close to order now: must come from stock on hand or orders already placed'),
 ('Needed In Period', '[Forecast Pcs]', N0, '7 Order plan', 'Forecast demand by the month it is needed'),
 ('Lifetime Actual', "CALCULATE ( [Actual Pcs], REMOVEFILTERS ( FY ) )", N0, '1 Actuals', 'All actual pieces 2009-26 for the current selection'),
 ('Selected Part Info', 'VAR p = SELECTEDVALUE ( Part[Part No] ) VAR f = SELECTEDVALUE ( Part[Family] ) RETURN IF ( ISBLANK ( p ), "All parts - pick one part to see its story", p & "  \u00b7  " & SELECTEDVALUE ( Part[Part Name] ) & "  \u00b7  " & f & "  \u00b7  ABC " & SELECTEDVALUE ( Part[ABC] ) & "  \u00b7  " & LOOKUPVALUE ( Family[Stage], Family[Family], f ) )', None, '6 Checks', 'Header line for the Part explorer page'),
 ('Data As Of', '"Actuals Apr 2009 - Oct 2026  |  Forecast Nov 2026 - Mar 2029  |  Built 29 Nov 2026"', None, '6 Checks', None),
]
table('Key Measures', [('Hide', 'string', {'hidden': True})], ['let', '    Source = #table(type table [Hide = text], {})', 'in', '    Source'], measures=M,
      desc='All report measures.')

# ---------------- expressions, relationships, model
open(f'{ROOT}/expressions.tmdl', 'w', encoding='utf-8').write(
f'''/// Folder holding the CSVs built from BigQuery + forecast script. Change here if the folder moves.
expression DataFolder = "{DATA_DIR}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]
\tlineageTag: {G()}

\tannotation PBI_ResultType = Text

/// Supplier lead time in months (order placed -> stock received). Change and refresh to replan.
expression LeadTimeMonths = 6 meta [IsParameterQuery = true, Type = "Number", IsParameterQueryRequired = true]
\tlineageTag: {G()}

\tannotation PBI_ResultType = Number

''')
rels = [("'Sales FY'.'Part No'", "Part.'Part No'"), ("Forecast.'Part No'", "Part.'Part No'"), ("Part.Family", "Family.Family"),
        ("'Sales FY'.'FY Start'", "FY.'FY Start'"), ("Forecast.Month", "Month.Month"), ("Month.'FY Start'", "FY.'FY Start'")]
open(f'{ROOT}/relationships.tmdl', 'w', encoding='utf-8').write(
    ''.join(f'relationship {G()}\n\tfromColumn: {a}\n\ttoColumn: {b}\n\n' for a, b in rels)
    + f'relationship {G()}\n\tisActive: false\n\tfromColumn: Forecast.\'Order Month\'\n\ttoColumn: Month.Month\n\n')
tables = ['Key Measures', 'Forecast', 'Sales FY', 'Part', 'Family', 'FY', 'Month', 'Lifecycle Curve', 'Seasonality', 'Forecast Accuracy']
import json
open(f'{ROOT}/model.tmdl', 'w', encoding='utf-8').write(
f'''model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-IN
\tdataAccessOptions
\t\tlegacyRedirects
\t\treturnErrorValuesAsNull

annotation __PBI_TimeIntelligenceEnabled = 0

annotation PBI_QueryOrder = {json.dumps(['DataFolder', 'LeadTimeMonths'] + tables)}

annotation PBI_ProTooling = ["DevMode"]

''' + ''.join(f'ref table {q(t)}\n' for t in tables) + '\nref cultureInfo en-US\n\n')
print(sorted(os.listdir(f'{ROOT}/tables')))
