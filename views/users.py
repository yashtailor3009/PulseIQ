"""Users & Devices - registered-user growth, engagement quadrants, handset brands."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import charts, components as ui, data, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    scope = sel.state if sel.state != ALL else "India"
    ui.hero("Users & Devices", f"Who is on the platform in {scope}, how engaged they are, and which handsets they use.",
            [("Brand data ends 2022 Q1", "warn")])
    tab1, tab2, tab3 = st.tabs(["👥 User growth", "🎯 Engagement quadrants", "📱 Handset brands"])
    with tab1:
        ns = data.national_series(b, data.Selection(**{**sel.__dict__, "metric": "Registered Users"}), sel.state)
        ui.show_plot(charts.trend_chart(ns, "users", "Registered users", sel.growth_basis, sel.granularity, sel.adjusted,
                                        f"{scope}: registered users keep growing, but more slowly each year"), key="us_trend")
        c = st.columns(3)
        c[0].markdown(ui.kpi_card("Users (latest)", metrics.fmt_count(float(ns["users"].iloc[-1])), None, "", ns["users"].tolist()), unsafe_allow_html=True)
        c[1].markdown(ui.kpi_card("Txns / user / qtr (latest)", f"{float(ns['txn_per_user'].iloc[-1]):.1f}", None, "", ns["txn_per_user"].tolist(), sub="engagement"), unsafe_allow_html=True)
        yoy = ns["users"].pct_change(1 if sel.granularity == "Annual" else 4).iloc[-1]
        c[2].markdown(ui.kpi_card("User growth YoY", metrics.fmt_pct(yoy, 1), None, "", None, sub="latest period"), unsafe_allow_html=True)
    with tab2:
        sf = data.state_frame(b, data.Selection(**{**sel.__dict__, "year": sel.year or 2022, "quarter": sel.quarter or 4}))
        if sel.adjusted:
            ui.callout("Showing the <b>adjusted</b> view - Telangana and Madhya Pradesh are far less extreme without the two flagged districts.")
        ui.show_plot(charts.engagement_scatter(sf), key="us_scatter")
        SG = F["sleeping_giants"]
        ui.callout(f"<b>Sleeping giants</b> (many users, below-median usage): {', '.join(SG['states'])}. Closing half the gap to the median would add roughly "
                   f"{SG['uplift_txns_per_qtr'] / 2e6:,.0f}M transactions per quarter without acquiring a single new user.")
    with tab3:
        bf = data.brand_frame(b, sel)
        c1, c2 = st.columns([1, 1.25])
        with c1:
            ui.show_plot(charts.brand_share_chart(bf, None if sel.brand == ALL else sel.brand), key="us_brand")
        with c2:
            top_b = bf["brand"].head(6).tolist()
            pick = top_b if sel.brand == ALL else list(dict.fromkeys([sel.brand] + top_b[:4]))
            ui.show_plot(charts.brand_trend_chart(b.bb, pick), key="us_btrend")
        if sel.brand != ALL:
            d = data.in_regions(b.bb[b.bb["period_id"] == 20221], sel.regions)
            d = d[d["brand"] == sel.brand].sort_values("brand_share", ascending=False).head(sel.top_n)
            ui.section(f"Where {sel.brand} is strongest (2022 Q1)", "share of each state's registered users")
            ui.show_table(pd.DataFrame({"State": d["state"], "Share of state users %": (d["brand_share"] * 100).round(1), "Users": d["user_count"]}))
        else:
            ui.callout("Pick a brand in the sidebar (8 · Device brand) to see the states where it is strongest.")
