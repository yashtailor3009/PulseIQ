<p align="center"><img src="assets/logo_full_light.png" width="420" alt="PulseIQ"></p>

# PulseIQ - India's Digital Payments Intelligence
SQL analysis · Streamlit dashboard · SQL playground · Power BI pack · PDF insights report · slide deck - all built on the **PhonePe Pulse** extracts (2018-2022, 36 states/UTs, 700+ districts).

## Quick start
```bash
pip install -r requirements.txt
streamlit run app.py            # the SQLite DB is built automatically on first run
# optional rebuilds
python -m etl.preprocess        # CSV -> clean -> SQLite star schema -> Power BI CSVs
python scripts/report_charts.py && python scripts/build_pdf.py          # PDF report
python scripts/export_deck_data.py && node scripts/build_pptx.js        # slide deck (needs pptxgenjs)
```
Python 3.10+. Streamlit ≥ 1.35 (the UI uses version-tolerant wrappers for the `width`/`use_container_width` rename).

## What is where
| Deliverable | Path |
|---|---|
| **SQL analysis** (schema + views) | `sql/01_schema_and_views.sql` |
| **SQL analysis** (38 queries, each with title / description / insight) | `sql/02_analysis_queries.sql` |
| **Data preprocessing** | `etl/preprocess.py` -> `data/processed/pulseiq.db`, `data_quality_report.md` |
| **Streamlit app** (10 pages) | `app.py`, `views/`, `pulseiq/` |
| **SQL live playground** (page 9 of the app) | `views/sql_playground.py`, `pulseiq/db.py` |
| **Power BI pack** (theme, 48 DAX measures, Power Query, guide, CSVs) | `powerbi/` |
| **PDF insights report** (20 pages) | `reports/PulseIQ_Insights_Report.pdf` |
| **Presentation** (19 slides, native charts, speaker notes) | `reports/PulseIQ_Presentation.pptx` |
| **Logo** (SVG + PNG) | `assets/` |
| **Tests** | `tests/` |

## Code organisation
```
app.py                    page config + routing only
pulseiq/config.py         paths, palette, geography lookups (no I/O)
pulseiq/db.py             connections, read-only SQL sandbox, query-library parser
pulseiq/data.py           Selection (all filters), DataBundle, state/district/KPI frames
pulseiq/metrics.py        pure maths: CAGR, growth, HHI, Pareto, Indian number formats
pulseiq/analysis.py       every headline fact, computed once (feeds app + PDF + deck)
pulseiq/insights.py       13 insight cards (evidence -> why -> so-what) + recommendations
pulseiq/charts.py         Plotly figure factories (annotated, takeaway titles)
pulseiq/theme.py          CSS + logo;   pulseiq/components.py  KPI cards, wrappers
pulseiq/sidebar.py        the 13 dropdowns
views/*.py                one module per page: render(sel, bundle, facts)
```

## The 13 dropdowns
Year · Quarter · State · District · Region(s) · Transaction type · Metric · Device brand · Top-N · Growth basis (YoY/QoQ) · Trend granularity · Map style · **Data view (Raw / Adjusted)**.

## Headline findings (details + reasons in the report)
* Value grew **40×** (₹1.6 → ₹64.3 lakh crore), CAGR 151%; users only 4.2× → growth is **usage-led** (2.9 → 27.7 txns/user/quarter).
* **Merchant payments** are now 53% of transactions (10% in 2018); P2P still holds 78% of value.
* Average ticket fell 9% in 2022 - **71% of that is mix**, not smaller payments.
* **Data-integrity finding:** Hyderabad and Chhindwara show a usage step-change in 2022 Q3 with flat user growth (~94% of that quarter's value increase). Telangana is #1 raw but #5 adjusted. The dashboard's *Adjusted* view shows both.

## Testing - what was and was not verified
* ✔ 23 unit/integration tests (`tests/`, run with `pytest`) - metrics, ETL totals, all 38 SQL queries, SQL-sandbox guard-rails, selection logic.
* ✔ `python tests/smoke_with_stubs.py` - executes every page's Python under 10 filter scenarios with stubbed Streamlit/Plotly (catches logic errors).
* ✔ PDF and PPTX were rendered and visually inspected; the PPTX passes the schema validator.
* ⚠ The development sandbox had **no internet**, so the app was **not run against real Streamlit/Plotly**. If a chart argument is rejected by your Plotly version, the page shows an error box (the app keeps running) - please report/fix the named call in `pulseiq/charts.py`.
* ⚠ No `.pbix` is shipped (binary, Windows-only); `powerbi/POWERBI_GUIDE.md` is a complete build recipe with tie-out numbers.

## Caveats
PhonePe-only data (low usage in a state ≠ low digital payments overall) · brand data ends 2022 Q1 · "Why" statements marked *External context* / *Hypothesis* are plausible drivers, not proven here · forecasts are scenarios.
