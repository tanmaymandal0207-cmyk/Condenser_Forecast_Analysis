<a href="../README.md">← Back to README</a>

# Power BI Forecast Dashboard

A Power BI project (PBIP format) for the client's management and purchasing team: actual condenser sales FY 2009–10 to date, a 3-year forecast with low/base/high bands, and a part-level order plan sized to the supply lead time. The method is in [docs/forecast-method.md](../docs/forecast-method.md).

## Pages

| Page | For | What it shows |
|---|---|---|
| **Overview** | Management | Headline cards, actual vs forecast by financial year, demand by lifecycle group, top car families, key messages |
| **Order plan** | Purchasing | What to order now and next quarter for each part, base and with-safety, using the lead-time parameter |
| **Part explorer** | Purchasing | One part at a time: history, forecast band, family and fitment |
| **Buy plan** | Purchasing | Filters by family, ABC class and stocking stage; Nov–Mar remainder, Feb–Jun peak-season need, monthly forecast band, part table |
| **Lifecycle** | Both | Lifecycle curve, monthly seasonality, stocking rule, each family's model age, stage and outlook |
| **Method** | Both | How the forecast is built, backtest accuracy, reconciliation check (lifetime total ties to BigQuery), launch years still to confirm |

## Semantic model

Star schema in TMDL ([`Condensers Power BI.SemanticModel/definition`](Condensers%20Power%20BI.SemanticModel/definition)):

```mermaid
erDiagram
    Family ||--o{ Part : "Family"
    Part ||--o{ "Sales FY" : "Part No"
    Part ||--o{ Forecast : "Part No"
    FY ||--o{ "Sales FY" : "FY Start"
    FY ||--o{ Month : "FY Start"
    Month ||--o{ Forecast : "Month / Order Month"
```

Plus stand-alone tables for the lifecycle curve, seasonality and backtest accuracy, and a **Key Measures** table with **50 DAX measures** (forecast and band, FY outlooks, peak-season need, order quantities with and without safety, past-due demand, reconciliation status, backtest WAPE and bias).

Two parameters: `DataFolder` (where the CSVs live) and `LeadTimeMonths` (default 6).

## Scripts

| Script | Does |
|---|---|
| [`family_rules.py`](scripts/family_rules.py) | Maps each part code to a car family, launch/end year and forecast clock |
| [`build.py`](scripts/build.py) | Builds the sales base, lifecycle curve, seasonality, backtest and the monthly forecast; stops if the lifetime total does not tie to 337,777.5 pcs |
| [`export_data.py`](scripts/export_data.py) | Adds % of peak, ABC class and stocking stage, writes the CSVs the model reads |
| [`gen_model.py`](scripts/gen_model.py) | Generates the TMDL semantic model (tables, relationships, measures) |
| [`gen_report.py`](scripts/gen_report.py) | Generates the first version of the report pages; later pages were edited in Power BI Desktop |

Paths in the scripts point to the original working folders; change them before running.

## Opening it

The part-level CSVs are client data and are **not** published, so the model opens without data. To explore the structure, open `Condensers Power BI.pbip` in a recent Power BI Desktop with Power BI Project (PBIP) support. The aggregated reference tables (lifecycle curve, seasonality, backtest accuracy) are in [`reference/`](reference/).

Part codes are anonymised with the `PC-` / `PCP-` prefix used across this repository.
