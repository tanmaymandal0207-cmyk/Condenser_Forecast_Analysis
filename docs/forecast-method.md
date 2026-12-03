<sub>[← Back to README](../README.md)</sub>

# Forecast Method: Run-rate × Lifecycle Curve

**Result:** a part-level demand forecast for FY 2026–27 (Nov–Mar) to FY 2028–29, built from 17.5 years of condenser sales, turned into a quarterly order plan with a 6-month supplier lead time.

| Figure | Value |
|---|---|
| Actual sales feeding the model | 337,777.5 pcs · 354 part codes · Apr 2009 – Oct 2026 |
| Car families modelled | 135 (49 from the lifecycle study + 86 mapped by fitment) |
| FY 2025–26 actual | 16,270 pcs |
| FY 2026–27 outlook (Apr–Oct actual + Nov–Mar forecast) | 21,337 pcs |
| FY 2027–28 forecast (base) | 18,326 pcs (−14.1%) |
| FY 2028–29 forecast (base) | 15,607 pcs |
| Order to place Oct–Dec 2026 (arrives Apr–Jun 2027 peak) | 8,333 pcs base · 12,138 with safety |

All figures are pieces. The forecast is an estimate; the band and the backtest below say how far to trust it.

## 1. Why a lifecycle model

Aftermarket condenser demand follows the **car**, not the code. A condenser starts selling a few years after a car launches, peaks when the fleet reaches repair age, and fades as cars are scrapped. So the forecast runs at **car-family** level (all codes and grades for one car added together), and each family is moved along a lifecycle curve according to its age.

Two clocks were tested in the lifecycle study: **model age** (years since the car's India launch) and **our age** (years since the distributor's first sale). Model age is used because it is known before the first sale and is the same for every distributor.

## 2. The lifecycle curve

Built from the **19 car families** whose production has ended *and* whose first sale is inside the data (after Apr 2009), so their full rise is visible. Each family's best year = 100; the curve is the median index at each model age, smoothed with a 3-year centred average.

| Model age (years) | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Median index | 5 | 21 | 36 | 54 | 40 | 61 | 70 | 74 | 69 | 73 | 51 | 64 | 48 | 47 | 27 | 17 | 11 | 9 |
| Smoothed (used) | 9 | 21 | 37 | 43 | 52 | 57 | 68 | 71 | 72 | 64 | 63 | 54 | 53 | 41 | 30 | 18 | 12 | 10 |
| Cars observed | 17 | 19 | 19 | 19 | 19 | 19 | 19 | 19 | 19 | 19 | 18 | 17 | 15 | 10 | 8 | 4 | 3 | 2 |

**Reading:** first sale about 3 years after launch, half of peak by year 5, peak around year 9, below 30% of peak after about year 14. Beyond age 19 the curve declines 15% a year.

**Basis families.** Only 6 of the 19 have completed their whole lifecycle (sales now below 30% of peak); 13 have ended production but still sell at 31–87% of peak.

| Status | Car families (part codes) |
|---|---|
| Complete (6) | Enjoy (PC-86201, PC-86202 …) · Xylo (PC-86449, PC-86372 …) · Civic (PC-86251 …) · Aveo (PC-86177) · Nano (PC-86538) · Corolla Altis 2008 (PC-86032) |
| Ended, still selling (13) | Swift gen2 / Ertiga (PC-86539) · Etios (PC-86580, PC-86656 …) · Beat (PC-86535, PC-86589 …) · Verna Fluidic (PC-86541) · i10 (PC-86266 …) · Duster / Terrano (PC-86428, PC-86909 …) · Ritz (PC-86367, PC-86370 …) · Eon (PC-86617) · Corolla Altis 2014 (PC-86934Q5, PC-86083) · XUV500 (PC-86657) · Brio / Amaze (PC-86581) · Sail (PC-86910, PC-86914 …) · Cruze (PC-86556Q5 …) |

28 further families have completed their lifecycle (Zen, Wagon R gen1, Indica, Innova, Maruti 800, Swift gen1 PC-86207 …) but sold before Apr 2009, so their rise and peak are missing and they are not in the curve.

**Weak point:** the tail after age 14 rests on 2–10 cars. Older families still selling (Swift gen2, Beat, Eon) fade more slowly than the curve, one reason the method under-forecasts.

## 3. Steps

1. **Run-rate anchor per family**

   ```latex
   \text{Anchor} = 0.5 \times \frac{\text{FY26-27 Apr–Oct}}{0.69} + 0.25 \times \text{FY25-26} + 0.25 \times \text{FY24-25}
   ```

   0.69 = Apr–Oct share of a normal year's condenser sales (median FY 2022–23 to 2025–26; COVID years excluded). The FY 2022–23 spike (open item A) is outside the anchor window.

2. **Lifecycle step**

   ```latex
   \text{Forecast}_{t+k} = \text{Anchor} \times \frac{C(a+k)}{C(a)}
   ```

   C = smoothed curve, a = model age in FY 2026–27, k = years ahead. A launch-ramp step is capped at ×2 a year.

3. **Run-rate clock (held flat)** for families the curve does not describe: nameplates in production since 2010 or earlier (Bolero, Scorpio, Eeco, Fortuner, mHawk engine family), premium imports, commercial vehicles and machines. 118 families use the lifecycle clock, 17 the run-rate clock.

4. **Split to parts** by each part's share of its family's sales in FY 2025–26 + FY 2026–27 YTD.

5. **Spread to months** by condenser seasonality (median FY 2022–23 to 2025–26):

   | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Jan | Feb | Mar |
   |---|---|---|---|---|---|---|---|---|---|---|---|
   | 16.4% | 14.7% | 13.7% | 7.6% | 7.8% | 5.1% | 4.1% | 3.7% | 4.0% | 5.3% | 8.3% | 9.4% |

6. **Order timing:** order month = need month − lead time (6 months, a model parameter). Quarters therefore shift by two: order in Oct–Dec, stock arrives Apr–Jun. Quantities are rounded up to whole pieces per part.

7. **Planning band** = backtest error for the family's volume tier (section 5). *With safety* = high end of the band.

## 4. Worked example: PC-86539 (Swift-New)

| Step | Calculation | Result |
|---|---|---|
| Family sales | Swift gen2 / Ertiga: FY24-25 2,801 · FY25-26 1,340 · FY26-27 Apr–Oct 1,699 | |
| Anchor | 0.5 × (1,699 ÷ 0.69) + 0.25 × 1,340 + 0.25 × 2,801 | 2,266 |
| Model age | Launched 2011 → age 15, next year 16 | run-down stage |
| Curve step | C(16) ÷ C(15) = 30.3 ÷ 40.7 | × 0.74 |
| Family FY 2027–28 | 2,266 × 0.74 | 1,691 |
| Part share | PC-86539 = 94.3% of the family | 1,595 |
| Apr–Jun 2027 | 16.4% + 14.7% + 13.7% = 44.7% of the year | 713.2 |
| **Order now (Oct–Dec 2026)** | rounded up | **714** |
| With safety | 713.2 × 1.40 (1,000+ tier) | 999 |

## 5. Backtest

The method was re-run from three past origins (FY 2021–22, 2023–24, 2024–25; the FY 2022–23 spike year was skipped as an origin) and compared with what actually sold, by family.

| Family volume | 1 year ahead: error (WAPE) | Bias | 2 years ahead: error | Bias |
|---|---|---|---|---|
| < 100 pcs / yr | 59% | −25% | 59% | −14% |
| 100 – 300 | 50% | −14% | 54% | −12% |
| 300 – 1,000 | 42% | −14% | 43% | −3% |
| 1,000+ | 40% | +1% | 22% | +17% |

The lifecycle curve beats a flat run-rate (1-year error 45.6% vs 49.3%; 2-year 46.6% vs 55.3%). Portfolio-level error was about 30–35%. Negative bias = the method tends to forecast low, which is why A-class parts are ordered at the high band.

## 6. Limitations

- **Gross demand only.** Stock on hand and open purchase orders are not yet in the model; net order = demand − usable stock − open POs (the Excel order plan has input columns for both).
- **Estimated launch years.** 74 of the 86 families mapped by fitment carry launch / end years from general knowledge, flagged *knowledge – verify* for client confirmation; 12 premium / CV / machine families have none and use the run-rate clock.
- **Thin curve tail** after age 14 (section 2).
- **Multi-fitment codes** (e.g. PC-86539 Swift / Ertiga, PC-86815 Swift gen3 / Baleno) are forecast as one family.
- **Open client items** A (FY 2022–23 spike), C (Apr–May 2019 overlap), E and F remain open.
