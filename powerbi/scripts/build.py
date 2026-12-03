"""Build forecast dataset for Power BI from:
 - sales_by_product_fy.csv  (BigQuery condenser_pilot.sales_by_product_fy export, 24 Nov 2026)
 - Condenser_Lifecycle_Two_Clocks_29Nov2026.xlsx (49 ended families, curves)
 - Post 2019 ERP monthly files (condenser seasonality)
Outputs CSVs to OUT."""
import re, sys, collections, json
import numpy as np, pandas as pd, openpyxl
sys.path.insert(0, '/home/claude/work')
from family_rules import R

SRC = '/mnt/user-data/uploads/Analysis'
LC = f'{SRC}/Condenser_Lifecycle_Two_Clocks_29Nov2026.xlsx'
OUT = '/home/claude/work/out'
import os; os.makedirs(OUT, exist_ok=True)

CUR_FY = 2026            # FY26-27 (start year)
YTD_SHARE = 0.69         # Apr-Oct share of condenser FY sales (median FY22-FY25)
FYS = list(range(2009, 2027))
fycol = lambda y: f'FY{str(y)[2:]}_{str(y+1)[2:]}'
fylab = lambda y: f'FY{str(y)[2:]}-{str(y+1)[2:]}'

# ---------------- sales
s = pd.read_csv('/home/claude/work/sales_by_product_fy.csv', thousands=',')
assert s.product_code.is_unique
TOTAL = s.total_pcs.sum(); assert abs(TOTAL - 337777.5) < 0.01

# ---------------- families
pn = pd.read_excel(LC, 'Part numbers', header=2); pn = pn[pn['Part number'].notna()]
tc = pd.read_excel(LC, 'Two clocks')
fam_of = dict(zip(pn['Part number'], pn['Car family']))
fam_rows = {}
for _, t in tc.iterrows():
    fam_rows[t['Car family']] = dict(Family=t['Car family'], Maker_Group=t['Group'], LaunchYear=int(t['Launch year']),
        OEMEndYear=int(t['OEM end year']), Clock='Lifecycle', YearsSource='lifecycle workbook (' + ('sourced' if t['Launch year sourced']=='yes' else 'to confirm') + ')',
        OEMEndSource=t['OEM end source'])
unmatched = []
for code in s.product_code:
    if code in fam_of: continue
    for pat, fam, ly, ey, clk in R:
        if re.search(pat, code):
            fam_of[code] = fam
            if fam not in fam_rows:
                fam_rows[fam] = dict(Family=fam, Maker_Group='3 In production' if ey is None else '4 Ended (not in lifecycle study)',
                    LaunchYear=ly, OEMEndYear=ey, Clock=clk, YearsSource='knowledge - verify' if ly else 'n/a', OEMEndSource=None)
            break
    else:
        unmatched.append(code)
assert not unmatched, unmatched
s['Family'] = s.product_code.map(fam_of)
fam = pd.DataFrame(fam_rows.values())
fam = fam[fam.Family.isin(s.Family)].copy()
# premium/non-car groups
fam.loc[fam.Clock.eq('Run-rate') & fam.LaunchYear.isna(), 'Maker_Group'] = '5 Premium / CV / machines'
# evergreen: in production and launched <=2010 -> run-rate clock
ever = fam.OEMEndYear.isna() & fam.LaunchYear.le(2010)
fam.loc[ever, 'Clock'] = 'Run-rate'

# ---------------- lifecycle curve (model age), smoothed
cv = pd.read_excel(LC, 'Curves', header=2).iloc[:, :3]
cv.columns = ['Age', 'Index', 'Cars']; cv = cv[pd.to_numeric(cv.Age, errors='coerce').notna()].astype(float)
cv = cv.set_index('Age')
sm = cv.Index.rolling(3, center=True, min_periods=1).mean()
curve = {int(a): max(v, 1.0) for a, v in sm.items()}
for a in range(20, 80): curve[a] = curve[a-1] * 0.85          # tail beyond observed ages
def C(a): return curve[max(0, int(a))]
def step(a, k):
    r = C(a + k) / C(a)
    return min(r, 2.0 ** k)                                   # cap launch ramp at x2 per year

# ---------------- seasonality (condenser rows of Busy monthly exports)
pat = re.compile(r'AGP?-?C?-?8[67]\d{3}', re.I)
M = collections.defaultdict(float)
for y in range(2019, 2027):
    ws = openpyxl.load_workbook(f'{SRC}/Post 2019 ERP Transactions/{y}.xlsx', read_only=True, data_only=True).active
    for r in ws.iter_rows(min_row=7, values_only=True):
        if pat.search(f'{r[0] or ""} {r[1] or ""}'):
            for m in range(12):
                v = r[3 + m]
                if isinstance(v, (int, float)): M[(y, m + 1)] += v
fymonths = lambda fy: [(fy, m) for m in range(4, 13)] + [(fy + 1, m) for m in range(1, 4)]
prof = []
for fy in (2022, 2023, 2024, 2025):
    ms = fymonths(fy); t = sum(M[k] for k in ms)
    prof.append([M[k] / t for k in ms])
prof = np.median(np.array(prof), axis=0); prof = prof / prof.sum()   # Apr..Mar
season = pd.DataFrame({'FYMonthNo': range(1, 13), 'Month': ['Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar'], 'Share': prof})
ytd_share_profile = prof[:7].sum()

# ---------------- family history
fh = s.groupby('Family')[[fycol(y) for y in FYS]].sum()
fh.columns = FYS

def anchor(h, fy, ytd_share=YTD_SHARE, partial=True):
    """Run-rate anchor at FY fy. Current FY is partial (Apr-Oct) -> annualise."""
    cur = h[fy] / ytd_share if partial else h[fy]
    return 0.5 * cur + 0.25 * h[fy - 1] + 0.25 * h[fy - 2]

def proj(f, a_fy, k):
    """multiplier for k years ahead of anchor year a_fy"""
    if f.Clock == 'Lifecycle' and pd.notna(f.LaunchYear):
        return step(a_fy - f.LaunchYear, k)
    return 1.0

# ---------------- backtest (1-yr and 2-yr ahead, origins FY21..FY24 full years)
famx = fam.set_index('Family')
bt = []
for org in (2021, 2023, 2024):            # skip FY22 origin (FY22-23 spike, open item A)
    for f, h in fh.iterrows():
        a = anchor(h, org, partial=False)
        if a < 20: continue
        for k in (1, 2):
            if org + k > 2025: continue
            bt.append(dict(origin=org, k=k, family=f, fc=a * proj(famx.loc[f], org, k), act=h[org + k]))
bt = pd.DataFrame(bt)
bt['ae'] = (bt.fc - bt.act).abs()
wape = bt.groupby('k').apply(lambda g: g.ae.sum() / g.act.sum()).to_dict()
bias = bt.groupby('k').apply(lambda g: g.fc.sum() / g.act.sum() - 1).to_dict()
# portfolio-level error (what purchasing budget sees)
port = bt.groupby(['origin', 'k'])[['fc', 'act']].sum(); port['ape'] = (port.fc / port.act - 1).abs()
port_err = port.groupby('k').ape.mean().to_dict()

# ---------------- forecast FY26-27 (remaining) .. FY28-29 at family level
rows = []
for f, h in fh.iterrows():
    fr = famx.loc[f]
    A = anchor(h, CUR_FY)
    ytd = h[CUR_FY]
    for k, fy in ((0, 2026), (1, 2027), (2, 2028)):
        base_fy = A * proj(fr, CUR_FY, k)
        rows.append(dict(Family=f, FY=fy, Base=base_fy))
ff = pd.DataFrame(rows)

# ---------------- split to parts by recent mix (FY25-26 + FY26-27 YTD)
s['mixw'] = s[fycol(2025)] + s[fycol(2026)]
fam_w = s.groupby('Family').mixw.transform('sum')
s['Mix'] = np.where(fam_w > 0, s.mixw / fam_w.replace(0, np.nan), 0.0)
s['Mix'] = s['Mix'].fillna(0)

# monthly forecast rows Nov-2026 .. Mar-2029
# planning band = backtest WAPE by family volume tier (FY26 remaining months: half band, 7/12 already actual)
TIER = {1: [(100, .59), (300, .50), (1000, .42), (1e12, .40)], 2: [(100, .59), (300, .54), (1000, .43), (1e12, .40)]}
def tier_band(v, k):
    for ub, b in TIER[k]:
        if v < ub: return b
mrows = []
for _, p in s[s.Mix > 0].iterrows():
    for _, fr in ff[ff.Family == p.Family].iterrows():
        fy = int(fr.FY)
        for i, mname in enumerate(season.Month):
            if fy == CUR_FY and i < 7:  # Apr-Oct actual already in
                continue
            cy = fy if i < 9 else fy + 1
            mno = i + 4 if i < 9 else i - 8
            base = fr.Base * p.Mix * prof[i]
            b = tier_band(fr.Base, 1 if fy <= 2027 else 2) * (0.5 if fy == CUR_FY else 1.0)
            mrows.append(dict(PartNo=p.product_code, Date=f'{cy}-{mno:02d}-01', FYStart=fy,
                              Base=round(base, 2), Low=round(base * (1 - b), 2), High=round(base * (1 + b), 2)))
fm = pd.DataFrame(mrows)

# ---------------- outputs
# fact_sales_fy (actuals)
fa = s.melt(id_vars=['product_code'], value_vars=[fycol(y) for y in FYS], var_name='c', value_name='Pcs')
fa['FYStart'] = fa.c.str[2:4].astype(int) + 2000
fa = fa[fa.Pcs != 0][['product_code', 'FYStart', 'Pcs']].rename(columns={'product_code': 'PartNo'})
assert abs(fa.Pcs.sum() - TOTAL) < 0.01
fa.to_csv(f'{OUT}/fact_sales_fy.csv', index=False)
fm.to_csv(f'{OUT}/fact_forecast_month.csv', index=False)

# dim_part
dp = s[['product_code', 'product_name', 'grade', 'catalog_status', 'vehicles', 'Family', 'first_sale', 'last_sale', 'total_pcs', 'Mix']].rename(
    columns={'product_code': 'PartNo', 'product_name': 'PartName', 'grade': 'Grade', 'catalog_status': 'CatalogueStatus',
             'vehicles': 'Fits', 'first_sale': 'FirstSale', 'last_sale': 'LastSale', 'total_pcs': 'LifetimePcs', 'Mix': 'FamilyMix'})
dp['PartName'] = dp.PartName.str.strip()
# ABC by FY27-28 base
f27 = fm[fm.FYStart == 2027].groupby('PartNo').Base.sum()
dp['Fcst_FY27'] = dp.PartNo.map(f27).fillna(0)
o = dp.sort_values('Fcst_FY27', ascending=False); cum = o.Fcst_FY27.cumsum() / o.Fcst_FY27.sum()
dp['ABC'] = dp.PartNo.map(dict(zip(o.PartNo, np.where(o.Fcst_FY27 <= 0, 'D (no demand)', np.where(cum <= .8, 'A', np.where(cum <= .95, 'B', 'C'))))))
dp.drop(columns='Fcst_FY27').to_csv(f'{OUT}/dim_part.csv', index=False)

# dim_family with stage
def stage(age):
    if age is None or pd.isna(age): return 'n/a (run-rate)'
    a = int(age)
    return ('1 Do not stock' if a <= 2 else '2 First stock' if a == 3 else '3 Ramp up' if a <= 6 else '4 Transition' if a == 7
            else '5 Peak stock' if a <= 12 else '6 Transition' if a == 13 else '7 Run down')
fam['ModelAgeNow'] = np.where(fam.LaunchYear.notna(), CUR_FY - fam.LaunchYear, np.nan)
fam['Stage'] = [stage(a) if c == 'Lifecycle' else 'n/a (run-rate)' for a, c in zip(fam.ModelAgeNow, fam.Clock)]
fam['RunDownTrigger'] = np.where(fam.LaunchYear.isna(), None,
                         np.where((fam.ModelAgeNow >= 14) | (fam.OEMEndYear.notna() & (CUR_FY - fam.OEMEndYear >= 4)), 'Yes', 'No'))
fam['Status'] = np.where(fam.OEMEndYear.isna(), 'In production', 'Production ended')
anc = {f: anchor(h, CUR_FY) for f, h in fh.iterrows()}
fam['RunRateAnchor'] = fam.Family.map(anc).round(1)
pk = fh.max(axis=1); pky = fh.idxmax(axis=1)
fam['PeakPcs'] = fam.Family.map(pk); fam['PeakFY'] = fam.Family.map(pky).map(fylab)
fam.to_csv(f'{OUT}/dim_family.csv', index=False)

# curve + seasonality + method notes
pd.DataFrame({'Age': list(range(0, 26)), 'MedianIndex': [cv.Index.get(a) for a in range(26)],
              'Cars': [cv.Cars.get(a) for a in range(26)], 'SmoothedIndex': [round(C(a), 1) for a in range(26)]}).to_csv(f'{OUT}/lifecycle_curve.csv', index=False)
season.to_csv(f'{OUT}/seasonality.csv', index=False)
bt.to_csv(f'{OUT}/backtest.csv', index=False)

meta = dict(TOTAL=TOTAL, YTD_SHARE=YTD_SHARE, ytd_share_profile=float(ytd_share_profile), wape=wape, bias=bias, port_err=port_err,
            fam_n=len(fam), parts=len(s), parts_with_fc=int((s.Mix > 0).sum()),
            fc_by_fy=ff.groupby('FY').Base.sum().round(0).to_dict(),
            fc_month_by_fy=fm.groupby('FYStart')[['Low', 'Base', 'High']].sum().round(0).to_dict('index'),
            ytd_actual=float(s[fycol(2026)].sum()), clocks=fam.Clock.value_counts().to_dict(),
            groups=fam.Maker_Group.value_counts().to_dict())
json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1, default=float)
print(json.dumps(meta, indent=1, default=float))
