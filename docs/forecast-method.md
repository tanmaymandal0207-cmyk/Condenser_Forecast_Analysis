<a href="../README.md">← Back to README</a>

# Forecast Method (Phase 3)

How the condenser forecast in the Power BI dashboard is built, how it was tested, and how far it can be trusted.

## 1. Inputs

| Input | Source | Check |
|---|---|---|
| Actual pieces per part per financial year, FY 2009–10 to FY 2026–27 (Apr–Oct) | BigQuery view `condenser_pilot.sales_by_product_fy` (Phase 2) | Lifetime total **337,777.5 pcs**, **354 parts** with sales, ties exactly and is shown on the Method page |
| Car family per part (135 families) | Client lifecycle workbook for 49 ended families; rule table [`family_rules.py`](../powerbi/scripts/family_rules.py) for the rest | Every part maps to one family; unmatched parts stop the build |
| Launch and OEM end year per family | Lifecycle workbook (sourced); other families from public sources, flagged *to confirm* | Shown on the Method page so the client can confirm them |
| Lifecycle curve: sales index by model age | 49 ended car families, median and smoothed index | [`lifecycle_curve.csv`](../powerbi/reference/lifecycle_curve.csv) |
| Monthly seasonality | Post-2019 monthly ERP files | [`seasonality.csv`](../powerbi/reference/seasonality.csv); monthly totals agree with BigQuery within about 1% |

## 2. Method: run-rate × lifecycle curve

Each family runs on one of two clocks:

- **Lifecycle clock** (cars with a known launch year): start from the family's recent run-rate (average of FY 2023–24 to FY 2025–26), then step it forward each year by the change in the lifecycle curve between the car's current age and its next age. A car in its ramp-up years grows; a car past its peak runs down.
- **Run-rate clock** (machines, premium imports, families with no reliable launch year): hold the recent run-rate.

Family forecasts are split back to parts by each part's share of the family's recent sales, then spread across months with the seasonality profile. The current year is **actual Apr–Oct + forecast Nov–Mar**.

Every forecast carries a **low / base / high band** sized from the backtest error for its volume tier.

## 3. Backtest

The method was re-run as if standing in earlier years and compared with what actually sold. Error is WAPE (weighted absolute percentage error); bias below zero means the forecast was too low.

| Horizon | Volume tier (pcs/yr) | Tests | WAPE | Bias |
|---|---|---|---|---|
| 1 year ahead | < 100 | 135 | 59% | −25% |
| 1 year ahead | 100–300 | 86 | 50% | −14% |
| 1 year ahead | 300–1,000 | 62 | 42% | −14% |
| 1 year ahead | 1,000+ | 6 | 40% | +1% |
| 2 years ahead | < 100 | 99 | 59% | −14% |
| 2 years ahead | 100–300 | 48 | 54% | −12% |
| 2 years ahead | 300–1,000 | 42 | 43% | −3% |
| 2 years ahead | 1,000+ | 2 | 22% | +17% |

**Reading it:** family-level accuracy is limited, and the method tends to forecast low for small families. That is why the dashboard always shows the band and the buy plan offers a *with-safety* quantity.

## 4. From forecast to buy plan

Supply lead time is about **6 months** from order to stock received. In Power Query each forecast month gets an **order month** = demand month − `LeadTimeMonths` (default 6, editable in Power BI), and an order status relative to the current quarter:

| Status | Rule | Meaning |
|---|---|---|
| 1 Past due | order month before this quarter | Too late to order; must come from stock on hand or orders already placed |
| 2 Place now | order month in this quarter | Stock arrives two quarters later |
| 3 Next quarter | order month in the next quarter | Plan for the next ordering round |
| 4 Later | after that | Visibility only |

**With safety** quantities use the high band instead of the base, rounded up per part. Stock on hand and open purchase orders are **not yet** in the model, so these are gross requirements, not net orders.

## 5. Results (base case, data to Oct 2026)

| | Pieces | Change |
|---|---|---|
| FY 2025–26 actual | 16,270 | |
| FY 2026–27 outlook (Apr–Oct actual 14,884 + Nov–Mar forecast 6,453) | 21,337 | +31% |
| FY 2027–28 forecast (band 9,835 – 26,818) | 18,326 | −14% |
| FY 2028–29 forecast (band 7,978 – 23,236) | 15,607 | −15% |
| Feb–Jun 2027 peak season | 11,921 base · 16,565 high | |

## 6. What is safe to present as fact

- **Fact:** actual sales, totals, peaks, % of peak. These tie to BigQuery.
- **Estimate:** forecasts, order quantities, ABC class and stocking stage. They depend on the method and on launch years, some still to be confirmed by the client.
