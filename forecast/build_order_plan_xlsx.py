import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
W='out'
dp=pd.read_csv(f'{W}/dim_part.csv'); df=pd.read_csv('data/powerbi_csv/dim_family.csv')
fa=pd.read_csv(f'{W}/fact_sales_fy.csv'); fm=pd.read_csv(f'{W}/fact_forecast_month.csv',parse_dates=['Date'])
acc=pd.read_csv('data/powerbi_csv/forecast_accuracy.csv')
fm['Order']=fm.Date-pd.DateOffset(months=6)
CQ=pd.Timestamp('2026-10-01')
fm['OQ']=fm.Order.dt.to_period('Q')          # calendar quarters = FY quarter boundaries
fm['NQ']=fm.Date.dt.to_period('Q')
def qlabel(q): s=q.start_time; e=q.end_time; return f"{s:%b}-{e:%b %y}"
oqs=sorted(q for q in fm.OQ.unique() if q.start_time>=CQ)
ob=fm[fm.Order>=CQ].groupby(['PartNo','OQ']).Base.sum().unstack().reindex(columns=oqs).fillna(0)
ob=np.ceil(ob.round(6)).astype(int)
now_hi=np.ceil(fm[fm.OQ==oqs[0]].groupby('PartNo').High.sum().round(6)).astype(int)
fy=fa.pivot_table(index='PartNo',columns='FYStart',values='Pcs',aggfunc='sum').fillna(0)
fcfy=fm.groupby(['PartNo','FYStart']).Base.sum().unstack().fillna(0)
past=fm[fm.Order<CQ].groupby('PartNo').Base.sum()

ARIAL='Arial'; INK='141414'; YEL='F5C400'
hdr_font=Font(name=ARIAL,bold=True,color='FFFFFF',size=10); hdr_fill=PatternFill('solid',fgColor=INK)
body=Font(name=ARIAL,size=10); bold=Font(name=ARIAL,size=10,bold=True)
inp_fill=PatternFill('solid',fgColor='FFFF00'); inp_font=Font(name=ARIAL,size=10,color='0000FF')
key_fill=PatternFill('solid',fgColor='FFF4C2'); grey=PatternFill('solid',fgColor='F1F0EC')
thin=Side(style='thin',color='D6D5D0'); bt=Border(top=Side(style='thin',color=INK))
N0='#,##0;(#,##0);-'; N1='#,##0.0;(#,##0.0);-'; P1='0.0%;(0.0%);-'

wb=Workbook()
def header(ws,row,cols,widths=None):
    for i,c in enumerate(cols,1):
        x=ws.cell(row=row,column=i,value=c); x.font=hdr_font; x.fill=hdr_fill
        x.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center')
    ws.row_dimensions[row].height=32
    if widths:
        for i,w in enumerate(widths,1): ws.column_dimensions[L(i)].width=w
def title(ws,t,sub):
    ws['A1']=t; ws['A1'].font=Font(name=ARIAL,size=16,bold=True)
    ws['A2']=sub; ws['A2'].font=Font(name=ARIAL,size=9,color='8C8B86')

# ---------------- Order Plan
op=wb.active; op.title='Order Plan'
title(op,'Order Plan by Part  ·  6-month lead time','Order in a quarter, stock arrives two quarters later. Quantities = forecast demand, rounded up per part. Enter stock and open POs in the yellow columns to get the net order.')
parts=dp[dp.PartNo.isin(ob.index)].copy()
parts['now']=parts.PartNo.map(ob[oqs[0]]); parts=parts.sort_values(['now','PartNo'],ascending=[False,True])
stage=df.set_index('Family').Stage
cols=['Part No','Part Name','Car family','ABC','Stocking stage','FY25-26 actual (pcs)','FY26-27 Apr-Oct actual (pcs)',
      'Nov 26-Mar 27 demand (from stock / open POs)','Stock on hand (enter)','Open POs (enter)',
      f'Order now {qlabel(oqs[0])} - base',f'Order now {qlabel(oqs[0])} - with safety','Net order now (base - cover left)','Next quarter '+qlabel(oqs[1])+' - base']
qcols=[f'Order {qlabel(q)}\narrives {qlabel(q+2)}' for q in oqs]
header(op,4,cols+qcols,[13,30,24,6,15,11,11,14,11,11,12,12,13,12]+[11]*len(qcols))
r0=5
for i,(_,p) in enumerate(parts.iterrows()):
    r=r0+i; pn=p.PartNo
    vals=[pn,p.PartName,p.Family,p.ABC,stage.get(p.Family,''),round(float(fy.loc[pn,2025]) if pn in fy.index else 0,1),
          round(float(fy.loc[pn,2026]) if pn in fy.index else 0,1),round(float(past.get(pn,0)),2),None,None,
          f'={L(15)}{r}',int(now_hi.get(pn,0)),
          f'=MAX(0,K{r}-MAX(0,I{r}+J{r}-H{r}))',f'={L(16)}{r}']
    vals+= [int(ob.loc[pn,q]) for q in oqs]
    for j,v in enumerate(vals,1):
        c=op.cell(row=r,column=j,value=v); c.font=body
        if j>=6: c.number_format=N0 if j!=6 and j!=7 else N1
    for j in (9,10): 
        c=op.cell(row=r,column=j); c.fill=inp_fill; c.font=inp_font; c.number_format=N0
    for j in (11,12,13): op.cell(row=r,column=j).fill=key_fill
rl=r0+len(parts)-1; rt=rl+2
op.cell(row=rt,column=1,value='Total').font=bold
for j in range(6,len(cols)+len(qcols)+1):
    c=op.cell(row=rt,column=j,value=f'=SUM({L(j)}{r0}:{L(j)}{rl})'); c.font=bold; c.number_format=N0; c.border=bt
op.cell(row=rt+2,column=1,value='How to use').font=bold
notes=['Yellow cells: enter stock on hand and open POs per part (pieces). Everything else is calculated.',
       'Net order now = Order now (base) minus whatever stock and open POs are left after covering Nov 26 - Mar 27 demand. Example: demand 656, stock 500, open POs 300 -> 144 pcs left over -> order 714 - 144 = 570.',
       'With safety = high end of the forecast band (+40% for big families, up to +59% for small). Suggested: safety for A-class parts, base for B and C.',
       'Quarter columns: order quantity per order quarter; stock arrives two quarters later. Source: forecast as of 29 Nov 2026, sales data to Oct 2026.']
for k,n in enumerate(notes): op.cell(row=rt+3+k,column=1,value=n).font=Font(name=ARIAL,size=9)
op.freeze_panes='C5'; op.auto_filter.ref=f'A4:{L(len(cols)+len(qcols))}{rl}'

# ---------------- Quarter Summary
qs=wb.create_sheet('Quarter Summary')
title(qs,'Orders and Arrivals by Quarter','Totals from the Order Plan sheet. Each order arrives two quarters later.')
header(qs,4,['Order quarter','Stock arrives','Order qty - base (pcs)','A-class (pcs)','B-class (pcs)','C-class (pcs)'],[16,16,18,14,14,14])
for i,q in enumerate(oqs):
    r=5+i; col=L(len(cols)+1+i)
    qs.cell(row=r,column=1,value=qlabel(q)); qs.cell(row=r,column=2,value=qlabel(q+2))
    qs.cell(row=r,column=3,value=f"='Order Plan'!{col}{rt}")
    for k,a in enumerate('ABC'):
        qs.cell(row=r,column=4+k,value=f"=SUMIFS('Order Plan'!{col}{r0}:{col}{rl},'Order Plan'!$D${r0}:$D${rl},\"{a}\")")
    for j in range(1,7):
        c=qs.cell(row=r,column=j); c.font=Font(name=ARIAL,size=10,color='008000' if j>=3 else '000000'); 
        if j>=3: c.number_format=N0
rq=5+len(oqs)
qs.cell(row=rq,column=1,value='Total').font=bold
for j in range(3,7):
    c=qs.cell(row=rq,column=j,value=f'=SUM({L(j)}5:{L(j)}{rq-1})'); c.font=bold; c.number_format=N0; c.border=bt
qs.cell(row=rq+2,column=1,value='The first row (order now) is the decision for this quarter: it covers the Apr-Jun 2027 peak season.').font=Font(name=ARIAL,size=9)

# ---------------- Family Outlook
fo=wb.create_sheet('Family Outlook')
title(fo,'Car Family Outlook','Demand follows the car: one row per car family. Model age = 2026 minus India launch year.')
fcols=['Car family','Lifecycle group','Status','Launch year','OEM end year','Model age now','Stocking stage','Peak FY','Peak pcs',
       'FY25-26 actual','FY26-27 outlook','FY27-28 forecast','FY28-29 forecast','FY27-28 vs FY26-27','Years source']
header(fo,4,fcols,[26,26,16,10,10,10,16,10,10,11,11,11,11,11,26])
pf=dp[['PartNo','Family']]
famact=fa.merge(pf,on='PartNo').pivot_table(index='Family',columns='FYStart',values='Pcs',aggfunc='sum').fillna(0)
famfc=fm.merge(pf,on='PartNo').groupby(['Family','FYStart']).Base.sum().unstack().fillna(0)
d=df.copy(); d['o26']=d.Family.map(famact[2026]).fillna(0)+d.Family.map(famfc[2026]).fillna(0)
d['f27']=d.Family.map(famfc[2027]).fillna(0); d=d.sort_values('f27',ascending=False)
for i,(_,x) in enumerate(d.iterrows()):
    r=5+i
    v=[x.Family,x['Lifecycle Group'],x.Status,None if pd.isna(x['Launch Year']) else int(x['Launch Year']),
       None if pd.isna(x['OEM End Year']) else int(x['OEM End Year']),None if pd.isna(x['Model Age Now']) else int(x['Model Age Now']),
       x.Stage,x['Peak FY'],x['Peak Pcs'],famact.loc[x.Family,2025] if x.Family in famact.index else 0,
       round(x.o26,2),round(x.f27,2),round(float(famfc.loc[x.Family,2028]) if x.Family in famfc.index else 0,2),
       f'=IF(K{r}=0,"",L{r}/K{r}-1)',x['Years Source']]
    for j,val in enumerate(v,1):
        c=fo.cell(row=r,column=j,value=val); c.font=body
        if j in (9,10,11,12,13): c.number_format=N0
        if j==14: c.number_format=P1
        if j in (4,5,6): c.number_format='0'
rf=4+len(d)
fo.cell(row=rf+1,column=1,value='Total').font=bold
for j in (10,11,12,13):
    c=fo.cell(row=rf+1,column=j,value=f'=SUM({L(j)}5:{L(j)}{rf})'); c.font=bold; c.number_format=N0; c.border=bt
c=fo.cell(row=rf+1,column=14,value=f'=IF(K{rf+1}=0,"",L{rf+1}/K{rf+1}-1)'); c.font=bold; c.number_format=P1; c.border=bt
fo.freeze_panes='B5'; fo.auto_filter.ref=f'A4:O{rf}'

# ---------------- Sales History
sh=wb.create_sheet('Sales History')
title(sh,'Actual Sales by Part and Financial Year (pcs)','Source: BigQuery condenser_pilot (all code decisions applied). FY = Apr-Mar. FY26-27 = Apr-Oct 2026 only.')
yrs=list(range(2009,2027)); lab=lambda y: f'FY{str(y)[2:]}-{str(y+1)[2:]}'
header(sh,4,['Part No','Part Name','Car family']+[lab(y) for y in yrs[:-1]]+['FY26-27 (Apr-Oct)','Lifetime total'],[13,30,24]+[9]*len(yrs)+[12])
allp=dp.sort_values('LifetimePcs',ascending=False)
for i,(_,p) in enumerate(allp.iterrows()):
    r=5+i; v=[p.PartNo,p.PartName,p.Family]+[float(fy.loc[p.PartNo,y]) if p.PartNo in fy.index and y in fy.columns else 0 for y in yrs]
    for j,val in enumerate(v,1):
        c=sh.cell(row=r,column=j,value=val); c.font=body
        if j>3: c.number_format=N1
    c=sh.cell(row=r,column=len(v)+1,value=f'=SUM(D{r}:{L(len(v))}{r})'); c.font=body; c.number_format=N1
rs=4+len(allp)
sh.cell(row=rs+1,column=1,value='Total').font=bold
for j in range(4,len(yrs)+5):
    c=sh.cell(row=rs+1,column=j,value=f'=SUM({L(j)}5:{L(j)}{rs})'); c.font=bold; c.number_format=N1; c.border=bt
sh.freeze_panes='D5'; sh.auto_filter.ref=f'A4:{L(len(yrs)+4)}{rs}'
tot_cell=f"'Sales History'!{L(len(yrs)+4)}{rs+1}"

# ---------------- Method
me=wb.create_sheet('Method & Checks')
title(me,'Method, Accuracy and Checks','How the numbers are built and how far to trust them.')
me.column_dimensions['A'].width=34; me.column_dimensions['B'].width=18; me.column_dimensions['C'].width=16; me.column_dimensions['D'].width=12
me['A4']='Reconciliation'; me['A4'].font=bold
me['A5']='Lifetime pcs in this workbook'; me['B5']=f'={tot_cell}'; me['B5'].number_format=N1; me['B5'].font=Font(name=ARIAL,size=10,color='008000')
me['A6']='BigQuery total (condenser_pilot)'; me['B6']=337777.5; me['B6'].number_format=N1; me['B6'].font=inp_font
me['C6']='Source: BigQuery export, 24 Nov 2026'; me['C6'].font=Font(name=ARIAL,size=9,color='8C8B86')
me['A7']='Check'; me['B7']='=IF(ABS(B5-B6)<0.01,"OK - ties","CHECK")'; me['B7'].font=bold
steps=['1. Recent sales rate per car family = 50% x FY26-27 (Apr-Oct / 0.69 to a full year) + 25% FY25-26 + 25% FY24-25.',
 '2. Adjust for car age with the lifecycle curve from 19 ended families: first sale ~yr 3, peak ~yr 9, below 30% of peak after ~yr 14.',
 '3. Long-running nameplates (Bolero, Scorpio, Eeco, Fortuner), premium imports, CVs and machines: held at the recent rate.',
 '4. Split each family to parts by recent sales mix; spread across months by condenser seasonality (Apr-Jun ~45% of a year).',
 '5. Order quarter = need quarter minus 2 (6-month lead time); quantities rounded up per part.',
 '6. Safety = high end of the band from testing the method on past years (table below).',
 'Not yet included: stock on hand and open POs (enter them on the Order Plan sheet). Launch years for 86 newer families are estimates to confirm.']
me['A9']='Method'; me['A9'].font=bold
for k,s in enumerate(steps): me.cell(row=10+k,column=1,value=s).font=Font(name=ARIAL,size=10)
ra=10+len(steps)+1
me.cell(row=ra,column=1,value='Backtest accuracy (lower error = better)').font=bold
for j,h in enumerate(['Horizon','Family volume','Error (WAPE)','Bias'],1):
    c=me.cell(row=ra+1,column=j,value=h); c.font=hdr_font; c.fill=hdr_fill
for i,(_,x) in enumerate(acc.iterrows()):
    r=ra+2+i
    for j,val in enumerate([x.Horizon,x['Volume Tier'].split('  ')[-1],x.WAPE,x.Bias],1):
        c=me.cell(row=r,column=j,value=val); c.font=body
        if j>=3: c.number_format='0%;-0%;0%'

# ---------------- Read Me (first)
rm=wb.create_sheet('Read Me',0)
title(rm,'Condenser Demand Forecast & Order Plan','Prepared for the client  ·  forecast as of 29 Nov 2026  ·  sales data Apr 2009 - Oct 2026')
rm.column_dimensions['A'].width=46; rm.column_dimensions['B'].width=16; rm.column_dimensions['C'].width=60
rm['A4']='Headline numbers'; rm['A4'].font=bold
ki=[('Order now (by 31 Dec 2026) - base',f"='Order Plan'!K{rt}",'Arrives Apr-Jun 2027 (peak season)'),
    ('Order now - with safety',f"='Order Plan'!L{rt}",'High end of the forecast band'),
    ('Net order now (after stock & open POs)',f"='Order Plan'!M{rt}",'Equals base until stock and POs are entered'),
    ('Next quarter order (Jan-Mar 2027) - base',f"='Order Plan'!N{rt}",'Arrives Jul-Sep 2027'),
    ('Nov 26 - Mar 27 demand',f"='Order Plan'!H{rt}",'Inside the lead time: cover from stock / open POs'),
    ('FY25-26 actual',f"='Family Outlook'!J{rf+1}",'Pieces sold Apr 2025 - Mar 2026'),
    ('FY26-27 outlook',f"='Family Outlook'!K{rf+1}",'Apr-Oct actual + Nov-Mar forecast'),
    ('FY27-28 forecast',f"='Family Outlook'!L{rf+1}",'Base forecast'),
    ('FY28-29 forecast',f"='Family Outlook'!M{rf+1}",'Base forecast')]
for i,(a,f,n) in enumerate(ki):
    r=5+i; rm.cell(row=r,column=1,value=a).font=body
    c=rm.cell(row=r,column=2,value=f); c.number_format=N0; c.font=Font(name=ARIAL,size=11,bold=True,color='008000')
    rm.cell(row=r,column=3,value=n).font=Font(name=ARIAL,size=9,color='8C8B86')
    if i<3: rm.cell(row=r,column=2).fill=key_fill
rm['A15']='Sheets'; rm['A15'].font=bold
sheets=[('Order Plan','What to order, per part, per quarter. Enter stock and open POs in the yellow columns.'),
 ('Quarter Summary','Total order per quarter and when it arrives, split by ABC class.'),
 ('Family Outlook','Every car family: lifecycle stage, peak, and FY26-27 to FY28-29 outlook.'),
 ('Sales History','Actual pieces per part per financial year, 2009-10 to 2026-27 (Apr-Oct).'),
 ('Method & Checks','How the forecast is built, its accuracy on past years, and the reconciliation check.')]
for i,(a,b) in enumerate(sheets):
    rm.cell(row=16+i,column=1,value=a).font=bold; rm.cell(row=16+i,column=2,value=b).font=body
rm['A22']='Colour key'; rm['A22'].font=bold
rm['A23']='Yellow cell, blue text'; rm['A23'].fill=inp_fill; rm['A23'].font=inp_font; rm['B23']='Your input (stock, open POs)'
rm['A24']='Light yellow'; rm['A24'].fill=key_fill; rm['B24']='Key order quantities'
rm['A25']='Green text'; rm['A25'].font=Font(name=ARIAL,size=10,color='008000'); rm['B25']='Pulled from another sheet'
rm['A27']='Note: forecasts are estimates (see Method & Checks). Quantities are gross demand until stock and open POs are entered.'
rm['A27'].font=Font(name=ARIAL,size=9,italic=True)
for ws in wb.worksheets: ws.sheet_view.showGridLines=False
out='out/Condenser_Order_Plan.xlsx'
wb.save(out); print(out, 'parts',len(parts),'oqs',[qlabel(q) for q in oqs], 'rt',rt)
