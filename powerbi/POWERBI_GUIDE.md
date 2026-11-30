# PulseIQ - Power BI build guide

> **Honest note:** a `.pbix` is a binary file that only Power BI Desktop (Windows) can create, so it is **not** included.
> Everything else is: tidy data, Power Query, **48 DAX measures**, a theme, page designs and a checklist.
> Following this guide takes about **30-45 minutes** and gives a dashboard that mirrors the Streamlit app.

## 0. What is in this folder
| File | Use |
|---|---|
| `data/*.csv` | 7 tidy tables exported from the SQL star schema (`python -m etl.preprocess`) |
| `power_query.m` | M code for every table + 3 selector tables |
| `measures.dax` | 48 measures (growth, CAGR, Pareto/ABC, HHI, mix, brands, data-integrity, dynamic metric) |
| `PulseIQ_theme.json` | View > Themes > *Browse for themes* - midnight palette, dropdown slicers, rounded cards |

## 1. Load the data (5 min)
1. **Home → Transform data → Manage parameters → New**: `DataFolder` (Text) = `C:\...\PulseIQ\powerbi\data\` (trailing backslash).
2. Add one **Blank Query** per block in `power_query.m`; rename each query exactly as the `// QUERY NAME:` comment says.
3. **Close & Apply.**

## 2. Model (5 min) - Model view
Create these relationships (all **one-to-many, single direction**):

```
dim_state[state]       →  fact_state_quarter[state]   fact_trans_type[state]   fact_brand[state]
                          fact_district[state]        fact_top_districts[state]
dim_period[period_id]  →  (the same five fact tables on [period_id])
```
* Selector tables `Metric Selector`, `Data View`, `Growth Basis` stay **disconnected**.
* Create an empty table `_Measures`, paste every measure from `measures.dax` (use display folders 1-10).
* Set data categories: `dim_state[state]` = *State or Province*, `dim_state[country]` = *Country*, `latitude`/`longitude` = *Latitude/Longitude*.
* Sort `dim_period[period_label]` by `period_index`; `Metric Selector[Metric]` by `Sort`; same for the other selectors.
* Hide key columns (`period_id`, `state_id`) and all fact columns; keep only measures visible.

**Golden rules (also in the SQL file):** `registered_users` is a *cumulative snapshot* - use `[Registered Users]`, never `SUM` it across quarters. Money is in ₹ (INR); `[Total Value (Cr)]` converts to crore.

## 3. Theme & canvas
View → *Browse for themes* → `PulseIQ_theme.json`. Canvas 1920×1080 (View → Page view → Actual size). Page background `#0B0F1E` is set by the theme.

## 4. The 13 dropdowns (brief required ≥ 10)
Add each as a **Slicer → Format → Slicer settings → Style: Dropdown**, then **Sync slicers** across pages (View → Sync slicers).

| # | Slicer | Field |
|---|---|---|
| 1 | Year | `dim_period[year]` |
| 2 | Quarter | `dim_period[quarter_label]` |
| 3 | State / UT | `dim_state[state]` |
| 4 | District | `fact_district[state_district]` |
| 5 | Region | `dim_state[region]` |
| 6 | Transaction type | `fact_trans_type[trans_type]` |
| 7 | Metric (drives map & bars) | `'Metric Selector'[Metric]` → measure `[Selected Metric]` |
| 8 | Device brand | `fact_brand[brand]` |
| 9 | Top-N | Visual-level **Top N filter** (5/10/15/20) via *What-if parameter* `TopN` |
| 10 | Growth basis | `'Growth Basis'[Basis]` → measure `[Selected Growth %]` |
| 11 | Granularity | Field parameter (Quarter vs Year axis) - Modeling → New parameter → Fields |
| 12 | Map layer | Bookmarks: *Bubble map* / *Filled map* (selection pane toggles) |
| 13 | Data view | `'Data View'[View]` → measure `[Value (Selected View, INR)]` |

## 5. Pages & visuals (mirror the Streamlit pages)
**Page 1 - Executive Overview**
* 6 **Card** visuals: `[Total Value (Cr)]` (use `[Value Label]`), `[Total Transactions]`, `[Registered Users]`, `[Avg Ticket (INR)]`, `[Txns per User per Qtr]`, `[Value CAGR 2018-22]`. Add **Reference label** = `[Growth Arrow]`, colour by `[Growth Colour]`.
* **Combo chart**: axis `dim_period[period_label]`, columns `[Total Value (Lakh Cr)]`, line `[Selected Growth %]`. Add **text-box annotations** at 2020 Q2 ("COVID-19 lockdown: only QoQ decline") and 2022 Q3 ("Hyderabad/Chhindwara step-change").
* **Bar chart**: `dim_state[state]` × `[Selected Metric]`, Top N filter.
* **Donut**: `fact_trans_type[trans_type]` × `[Type Count Share %]`.

**Page 2 - Geo Explorer**
* **Map** (bubble): Latitude/Longitude from `dim_state`, Size = `[Selected Metric]`, Legend/colour = `dim_state[region]`; tooltip page with `[Value Share %]`, `[Txns per User per Qtr]`.
* **Filled map**: Location = `dim_state[state]` (+ `country`), colour saturation = `[Selected Metric]`. (If a state shows blank, use *Azure Maps* or a TopoJSON **Shape map** of India's states.)
* **Treemap**: `dim_state[region]` > `dim_state[state]` × `[Total Value (Cr)]`.
* District **table** with drill-through from the map (`fact_district[district]`, `[Total Value (Cr)]`).

**Page 3 - Growth & Trends**: line chart (`[Value YoY %]` and `[Value QoQ %]` by quarter), **matrix heat-map** states × year with `[Value YoY %]` (conditional formatting), CAGR bar (`[Value CAGR 2018-22]` by state, Top N), KPI visual for `[Users CAGR 2018-22]`.

**Page 4 - Transaction Types**: 100 % stacked column (`dim_period[year]` × `[Type Count Share %]` by `trans_type`), line of `[Avg Ticket by Type (INR)]`, bar of `[Merchant Value Share %]` by state (highest & lowest).

**Page 5 - Users & Devices**: line of `[Registered Users]`, scatter (X = `[Registered Users]`, Y = `[Txns per User per Qtr]`, size = `[Total Value (Cr)]`, details = state) + average lines → "Sleeping giants", bar of `[Brand Share %]` by `brand`.

**Page 6 - Top Performers**: Pareto (columns `[Value Share %]`, line `[Cumulative Value Share %]`, states sorted desc), table with `[ABC Class]`, `[State Value Rank]`; two bars from `fact_top_districts` (`txn_amount` and `registered_users`) → *top transactions vs top users*.

**Page 7 - Insights & Data integrity**: clustered columns `[Value QoQ %]` vs `[Adjusted Value QoQ %]` for 2021-22; cards `[Value Flagged Share %]`; text boxes with the findings from the PDF report.

## 6. Tie-out checklist (verify the import)
With **no slicers selected** the numbers must match:

| Check | Expected |
|---|---|
| `[Total Transactions]` Year = 2022 | **39,301,293,734** |
| `[Total Value (Cr)]` Year = 2022 | **6,426,633** (₹64.27 lakh crore) |
| `[Registered Users]` Year 2022, Q4 | **433,946,553** |
| `[Value CAGR 2018-22]` | **150.8 %** |
| `[Top 5 Share %]` Year = 2022 | **53.9 %** |
| `[Value Adjusted (INR)]` ÷ `[Value Raw …]` Year 2022 | adjusted ≈ ₹58.9 lakh cr (flagged ≈ 8.4 %) |

## 7. Publish, "live" and security
* **Publish** to Power BI Service (Home → Publish). Set a **scheduled refresh** if the CSV folder changes; for a truly live source, load the SQLite tables into PostgreSQL/SQL Server and switch the queries to **DirectQuery**.
* **Security:** the data are public aggregates, but if you share one workspace use **Row-level security** on `dim_state[region]` (Modeling → Manage roles) and publish as *Viewer* access.
* **Performance:** hide unused columns, keep relationships single-direction, avoid high-cardinality slicers (district) outside a dropdown.

## 8. Analysis to write on the report page (from the PDF)
See `reports/PulseIQ_Insights_Report.pdf` - 13 insights with evidence → *why* → *so what*, plus 6 recommendations.
