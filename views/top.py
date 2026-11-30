"""Top Performers - leaderboards for states and districts, Pareto, PhonePe's own 'top' tables."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import charts, components as ui, data, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    ui.hero("Top Performers", f"Leaderboards for {sel.period_label}: top states, top districts, and PhonePe's top-user vs top-transaction rankings.")
    sf = data.state_frame(b, sel)
    tab1, tab2, tab3 = st.tabs(["🏅 Top states", "🏙️ Top districts", "🆚 Top users vs top transactions"])
    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            ui.show_plot(charts.rank_bar(sf, "state", sel.metric_col, sel.metric, sel.top_n), key="tp_states")
        with c2:
            pt = metrics.pareto_table(sf, "state", "txn_amount")
            ui.show_plot(charts.pareto_chart(pt), key="tp_pareto")
        abc = pt.groupby("abc").agg(States=("state", "count"), Share=("share_pct", "sum")).round(1).reset_index()
        abc.columns = ["Class", "States", "Share of value %"]
        ui.show_table(abc)
    with tab2:
        d = data.district_frame(b, sel, None if sel.state == ALL else sel.state)
        if d.empty:
            st.info("No district data.")
        else:
            col = sel.metric_col if sel.metric_col in d.columns else "txn_amount_cr"
            d = d.assign(label=d["district"] + " (" + d["state"] + ")")
            ui.show_plot(charts.rank_bar(d, "label", col, sel.metric, sel.top_n, title=f"Top {sel.top_n} districts by {sel.metric.lower()}"), key="tp_dist")
    with tab3:
        t = b.top
        t = data.in_period(t, sel.year or 2022, sel.quarter or 4) if sel.quarter or sel.year else data.in_period(t, 2022, 4)
        if sel.state != ALL:
            t = t[t["state"] == sel.state]
        st.caption(f"PhonePe publishes separate top-10 district lists per state - ranked by transactions and by registered users. Showing {(sel.year or 2022)} Q{sel.quarter or 4}.")
        g = t.groupby(["state", "district"], as_index=False).agg(txn_amount=("txn_amount", "sum"), txn_count=("txn_count", "sum"), registered_users=("registered_users", "sum"))
        g["txn_amount_cr"] = g["txn_amount"] / 1e7
        g["label"] = g["district"] + " (" + g["state"] + ")"
        c1, c2 = st.columns(2)
        with c1:
            ui.show_plot(charts.rank_bar(g, "label", "txn_amount_cr", "Value", sel.top_n, title="Top districts by transaction value"), key="tp_tt")
        with c2:
            gu = g[g["registered_users"] > 0]
            ui.show_plot(charts.rank_bar(gu, "label", "registered_users", "Users", sel.top_n, title="Top districts by registered users"), key="tp_tu")
        ui.callout("Districts that rank high on value but lower on users are <b>high-value hubs</b> (business/trading centres); the reverse are <b>activation opportunities</b>.")
