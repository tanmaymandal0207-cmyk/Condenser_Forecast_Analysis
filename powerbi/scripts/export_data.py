import pandas as pd, numpy as np, os, json
W = '/home/claude/work/out'
O = '/mnt/user-data/outputs/pbip/Condenser analytics'
os.makedirs(O, exist_ok=True)
dp = pd.read_csv(f'{W}/dim_part.csv'); df = pd.read_csv(f'{W}/dim_family.csv')
fa = pd.read_csv(f'{W}/fact_sales_fy.csv'); fm = pd.read_csv(f'{W}/fact_forecast_month.csv')
bt = pd.read_csv(f'{W}/backtest.csv'); cv = pd.read_csv(f'{W}/lifecycle_curve.csv'); se = pd.read_csv(f'{W}/seasonality.csv')

# % of peak now: avg FY23-24..FY25-26 vs family peak (same rule as lifecycle workbook)
h = fa.merge(dp[['PartNo', 'Family']], on='PartNo').pivot_table(index='Family', columns='FYStart', values='Pcs', aggfunc='sum').fillna(0)
avg = h[[2023, 2024, 2025]].mean(axis=1)
df['AvgFY23_25'] = df.Family.map(avg).round(1)
df['PctPeakNow'] = (df.AvgFY23_25 / df.PeakPcs).round(3)
df['InStudy'] = np.where(df.Maker_Group.str.startswith(('1', '2')), 'Yes', 'No')
g4 = df.Maker_Group.str.startswith('4')
df.loc[g4, 'Maker_Group'] = np.where(df.loc[g4, 'PctPeakNow'] < 0.30, '1 Complete', '2 Car ended, still selling')
grp = {'1 Complete': '1 Ended - complete (<30% of peak)', '2 Car ended, still selling': '2 Ended - still selling',
       '3 In production': '3 In production', '5 Premium / CV / machines': '4 Premium / CV / machines'}
df['Maker_Group'] = df.Maker_Group.map(grp)
assert df.Maker_Group.notna().all()

fam = df.rename(columns={'Maker_Group': 'Lifecycle Group', 'LaunchYear': 'Launch Year', 'OEMEndYear': 'OEM End Year',
    'ModelAgeNow': 'Model Age Now', 'RunDownTrigger': 'Run-down Trigger', 'PeakFY': 'Peak FY', 'PeakPcs': 'Peak Pcs',
    'RunRateAnchor': 'Run-rate Anchor', 'YearsSource': 'Years Source', 'OEMEndSource': 'OEM End Source',
    'AvgFY23_25': 'Avg Pcs FY23-26', 'PctPeakNow': '% of Peak Now', 'InStudy': 'In Lifecycle Study', 'Clock': 'Forecast Clock'})
fam = fam[['Family', 'Lifecycle Group', 'Status', 'Forecast Clock', 'Launch Year', 'OEM End Year', 'Model Age Now', 'Stage',
           'Run-down Trigger', 'Peak FY', 'Peak Pcs', 'Avg Pcs FY23-26', '% of Peak Now', 'Run-rate Anchor', 'In Lifecycle Study',
           'Years Source', 'OEM End Source']]
for c in ['Launch Year', 'OEM End Year', 'Model Age Now']: fam[c] = fam[c].astype('Int64')
fam.to_csv(f'{O}/dim_family.csv', index=False)

part = dp.rename(columns={'PartNo': 'Part No', 'PartName': 'Part Name', 'CatalogueStatus': 'Catalogue Status', 'FirstSale': 'First Sale',
    'LastSale': 'Last Sale', 'LifetimePcs': 'Lifetime Pcs', 'FamilyMix': 'Family Mix'})
part['Part Name'] = part['Part Name'].str.replace(r'\s+', ' ', regex=True).str.strip()
part.to_csv(f'{O}/dim_part.csv', index=False)
fa.rename(columns={'PartNo': 'Part No', 'FYStart': 'FY Start'}).to_csv(f'{O}/fact_sales_fy.csv', index=False)
fm.rename(columns={'PartNo': 'Part No', 'Date': 'Month', 'FYStart': 'FY Start'}).to_csv(f'{O}/fact_forecast_month.csv', index=False)
cv.rename(columns={'MedianIndex': 'Median Index', 'SmoothedIndex': 'Smoothed Index'}).to_csv(f'{O}/lifecycle_curve.csv', index=False)
se.rename(columns={'FYMonthNo': 'FY Month No'}).to_csv(f'{O}/seasonality.csv', index=False)

bt['Volume Tier'] = pd.cut(bt.fc, [0, 100, 300, 1000, 1e12], labels=['1  <100 pcs/yr', '2  100-300', '3  300-1,000', '4  1,000+'])
acc = bt.groupby(['k', 'Volume Tier'], observed=True).apply(lambda g: pd.Series({'Tests': len(g), 'WAPE': g.ae.sum() / g.act.sum(),
                                                                          'Bias': g.fc.sum() / g.act.sum() - 1})).reset_index()
acc['Horizon'] = acc.k.map({1: '1 year ahead', 2: '2 years ahead'})
acc[['Horizon', 'Volume Tier', 'Tests', 'WAPE', 'Bias']].round(3).to_csv(f'{O}/forecast_accuracy.csv', index=False)

# checks
assert abs(fa.Pcs.sum() - 337777.5) < .01
assert set(dp.Family) <= set(fam.Family) and dp.PartNo.is_unique and fam.Family.is_unique
assert set(fm.PartNo) <= set(dp.PartNo)
print(fam['Lifecycle Group'].value_counts().to_dict())
print({f: os.path.getsize(f'{O}/{f}') for f in os.listdir(O)})
print(acc.round(3).to_string())
