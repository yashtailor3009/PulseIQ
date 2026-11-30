"""Project Guide - requirements traceability, data dictionary, data-quality report, how to run."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import components as ui, config as cfg

REQS = [
    ("Live geo-visualisation dashboard (Tableau / Power BI)", "Streamlit 'Geo Explorer' (bubble map, treemap, district drill-down) + Power BI pack in /powerbi (theme, DAX, Power Query, build guide)", "Geo Explorer; powerbi/"),
    ("≥ 10 dropdown options", "13 sidebar controls: year, quarter, state, district, region, transaction type, metric, device brand, top-N, growth basis, granularity, map style, data view", "Sidebar"),
    ("Merge the preprocessed files", "ETL merges the 6 CSVs into a star schema (2 dimensions + 6 facts) and analytical views", "etl/preprocess.py; sql/01"),
    ("Create a geo map; add layers (demographics, value)", "Map metric switchable across value / count / users / ticket / engagement; size + colour layers; regional summary", "Geo Explorer"),
    ("Design a clear, concise dashboard", "10 focused pages, KPI cards with sparklines, takeaway titles, annotations", "All pages"),
    ("Growth rate & KPIs (CAGR, YoY)", "CAGR cards, YoY/QoQ switch, YoY heat-map, CAGR leaderboard, rank movement", "Growth & Trends; SQL Q05-Q07"),
    ("KPIs for volume, engagement, revenue", "Transaction count, value, avg ticket, registered users, txns per user per quarter", "Executive Overview"),
    ("Plots for top users and top transactions", "Top states/districts, Pareto, PhonePe top-user vs top-transaction leaderboards", "Top Performers"),
    ("Trends, patterns, changes over time", "Annotated trend charts (COVID dip, data step-change), seasonality, forecast scenarios", "Growth & Trends"),
    ("Data accuracy", "18 automated validation checks; reconciliation of aggregated vs district totals; integrity detector Q36-Q38", "Data integrity tab; data_quality_report.md"),
    ("Dashboard functionality: interact, filter, drill down", "Global filters + state→district drill-down + compare states", "Sidebar; Geo Explorer"),
    ("Analyse the dashboards and give insights", "13 insights with evidence → why → so-what, plus 6 recommendations", "Insights & Why; PDF report; deck"),
    ("Secure, efficient, user-friendly", "Read-only SQL sandbox (SELECT-only, row cap, timeout), cached data loads, indexed star schema", "SQL Playground; db.py"),
]


def render(sel, b, F):
    ui.hero("Project Guide", "How PulseIQ maps to the project brief, the data model and how to run everything.")
    tab1, tab2, tab3, tab4 = st.tabs(["✅ Requirements map", "🗂️ Data model", "🧹 Data quality", "▶ How to run"])
    with tab1:
        ui.show_table(pd.DataFrame(REQS, columns=["Requirement (from the brief)", "How it is met", "Where"]), height=520)
    with tab2:
        st.markdown("""
**Star schema** - 2 dimensions, 6 facts, 9 analytical views (`sql/01_schema_and_views.sql`)

| Table | Grain | Key measures |
|---|---|---|
| `dim_state` | state / UT | region, lat/lon, UT flag |
| `dim_period` | quarter | year, quarter, label, index |
| `fact_agg_transaction` | state × quarter × payment type | `txn_count`, `txn_amount` |
| `fact_agg_user` | state × quarter × handset brand | `user_count`, `brand_share` |
| `fact_map_transaction` / `fact_map_user` | state × quarter × district | transactions, registered users |
| `fact_top_transaction` / `fact_top_user` | state × quarter × top-10 district | PhonePe's own leaderboards |
| `dq_flagged_district` | district | data-integrity register |

**Golden rules:** amounts are in ₹ (views expose crore); **registered users are cumulative snapshots - never sum them across quarters**; flows (counts, amounts) are additive.
""")
    with tab3:
        path = cfg.PROCESSED_DIR / "data_quality_report.md"
        if path.exists():
            st.markdown(path.read_text(encoding="utf-8"))
    with tab4:
        st.code("""pip install -r requirements.txt
python -m etl.preprocess        # optional - the app builds the DB on first run
streamlit run app.py""", language="bash")
        st.markdown("Open the **SQL Playground** page to run any of the 38 queries from `sql/02_analysis_queries.sql`.")
