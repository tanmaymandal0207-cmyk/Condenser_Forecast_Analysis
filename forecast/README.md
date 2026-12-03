<sub>[← Back to README](../README.md)</sub>

# forecast/

Python scripts that build the forecast, the Power BI model and report, and the client's Excel order plan. Method: [docs/forecast-method.md](../docs/forecast-method.md).

| Script | What it does | Reads | Writes |
|---|---|---|---|
| `family_rules.py` | Maps part codes outside the lifecycle study to car families, with launch / end year and forecast clock | — | (imported) |
| `build.py` | Lifecycle curve, seasonality, run-rate anchor, forecast by family → part → month, planning band, backtest | `sales_by_product_fy` export, lifecycle workbook, monthly sales files | `out/*.csv`, `out/meta.json` |
| `export_data.py` | Final CSVs for Power BI, lifecycle groups, accuracy table; asserts the total ties to 337,777.5 pcs | `out/` | `data/powerbi_csv/*.csv` |
| `gen_model.py` | Power BI semantic model as TMDL: tables, relationships, `LeadTimeMonths` parameter, measures | — | `powerbi/…SemanticModel/` |
| `gen_report.py` | Power BI report as PBIR: theme, six pages, phone layout | — | `powerbi/…Report/` |
| `build_order_plan_xlsx.py` | Client Excel order plan with live formulas and stock / open-PO input columns | `out/` | `out/Condenser_Order_Plan.xlsx` |

Run order: `build.py` → `export_data.py` → `gen_model.py` → `gen_report.py` → `build_order_plan_xlsx.py`.

Source data is not in the repository (see `.gitignore`); paths point to a local `data/` folder. Part codes use the anonymised `PC-` prefix.
