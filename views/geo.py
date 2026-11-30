"""Geo Explorer - interactive India bubble map, treemap and district drill-down."""
from __future__ import annotations

import streamlit as st

from pulseiq import charts, components as ui, data, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    ui.hero("Geo Explorer", f"{sel.metric} across India - {sel.period_label}. Bubble size and colour encode the metric; pick another metric or style in the sidebar.",
            [(sel.metric, ""), (sel.map_style + " map", "")])
    sf = data.state_frame(b, sel)
    if sf.empty:
        st.warning("No data for this selection.")
        return
    tab1, tab2, tab3 = st.tabs(["🗺️ Bubble map", "🧩 Treemap (region → state)", "🔎 District drill-down"])
    col = sel.metric_col
    with tab1:
        m, r = st.columns([2.2, 1])
        with m:
            ui.show_plot(charts.india_map(sf, col, sel.metric, sel.map_style, highlight=sel.state if sel.state != ALL else None), key="geo_map")
        with r:
            ui.show_plot(charts.rank_bar(sf, "state", col, sel.metric, sel.top_n, highlight=sel.state if sel.state != ALL else None), key="geo_rank")
            s = sf.sort_values(col, ascending=False)
            ui.callout(f"<b>{s.iloc[0]['state']}</b> leads on {sel.metric.lower()}. Top 5 hold "
                       f"<b>{s.head(5)['value_share_pct'].sum():.1f}%</b> of value in this selection.")
        reg = sf.groupby("region", as_index=False).agg(value_cr=("txn_amount_cr", "sum"), users=("users", "sum"), txns=("txn_count", "sum"))
        reg["share_%"] = (100 * reg["value_cr"] / reg["value_cr"].sum()).round(1)
        reg["value_cr"] = reg["value_cr"].round(0)
        ui.section("Regional summary", "region definitions follow the Zonal Councils; islands shown separately")
        ui.show_table(reg.sort_values("value_cr", ascending=False))
    with tab2:
        ui.show_plot(charts.treemap(sf), key="geo_tree")
    with tab3:
        state = sel.state if sel.state != ALL else sf.sort_values("txn_amount", ascending=False).iloc[0]["state"]
        st.caption(f"Showing **{state}** - choose a different state in the sidebar (3 · State / UT)." if sel.state == ALL else f"Showing **{state}**.")
        dfm = data.district_frame(b, sel, state)
        if dfm.empty:
            st.info("No district data for this selection.")
            return
        c1, c2 = st.columns([1.2, 1])
        with c1:
            ui.show_plot(charts.district_bars(dfm, col if col in dfm.columns else "txn_amount_cr", sel.metric, sel.top_n,
                                              f"Top {sel.top_n} districts in {state} by {sel.metric.lower()}"), key="geo_dist")
        with c2:
            top = dfm.sort_values("txn_amount", ascending=False).iloc[0]
            ui.callout(f"<b>{top['district']}</b> alone is <b>{top['share_pct']:.0f}%</b> of {state}'s value - "
                       f"{'a single-engine state' if top['share_pct'] > 40 else 'a fairly diversified state'}.")
            show = dfm.sort_values("txn_amount", ascending=False).head(25)[["district", "txn_amount_cr", "txn_count", "users", "avg_ticket", "share_pct"]].round(1)
            show.columns = ["District", "Value (₹ Cr)", "Transactions", "Users", "Avg ticket ₹", "Share of state %"]
            ui.show_table(show, height=360)
