"""Executive Overview - KPI scorecard, trend, auto-insights, rankings, payment mix."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import charts, components as ui, data, insights, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    scope = sel.state if sel.state != ALL else "India"
    pills = [(sel.period_label, ""), (scope, ""), ("Adjusted view" if sel.adjusted else "Raw data", "warn" if not sel.adjusted else "ok")]
    if sel.trans_type != ALL:
        pills.append((sel.trans_type, ""))
    ui.hero(f"{scope}: digital-payments scorecard", "Headline KPIs, momentum and what is driving them - all filters in the sidebar apply.", pills)

    kp = data.kpis(b, sel)
    ns_all = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Quarterly"}), sel.state)
    cur, dl = kp["cur"], kp["delta"]
    if not cur:
        st.warning("No data for this selection.")
        return
    cmp_lbl = "vs prior yr" if (kp["prior"] and kp["prior"][1] == sel.quarter and sel.growth_basis == "YoY") or sel.quarter is None else "vs prior qtr"

    # long-run CAGR for the scope (always 2018 -> 2022 annual)
    ann = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Annual"}), sel.state)
    cagr_v = None
    if len(ann) >= 5:
        cagr_v = metrics.cagr(float(ann["txn_amount_cr"].iloc[0]), float(ann["txn_amount_cr"].iloc[-1]), 4)

    ui.kpi_row([
        ui.kpi_card("Transaction value", metrics.fmt_inr(cur["txn_amount"]), dl.get("txn_amount"), cmp_lbl, ns_all["txn_amount_cr"].tolist()),
        ui.kpi_card("Transactions", metrics.fmt_count(cur["txn_count"]), dl.get("txn_count"), cmp_lbl, ns_all["txn_count"].tolist()),
        ui.kpi_card("Registered users", metrics.fmt_count(cur["users"]), dl.get("users"), cmp_lbl, ns_all["users"].tolist(), sub="cumulative snapshot"),
        ui.kpi_card("Avg ticket size", f"₹{cur['avg_ticket']:,.0f}", dl.get("avg_ticket"), cmp_lbl, ns_all["avg_ticket"].tolist(), sub="value ÷ transactions"),
        ui.kpi_card("Txns / user / qtr", f"{cur['txn_per_user']:.1f}", dl.get("txn_per_user"), cmp_lbl, ns_all["txn_per_user"].tolist(), sub="engagement"),
        ui.kpi_card("Value CAGR 2018→22", metrics.fmt_pct(cagr_v, 0, signed=False) if cagr_v else "-", None, "", None, sub="compound annual growth"),
    ])

    sf = data.state_frame(b, sel)
    left, right = st.columns([2.1, 1])
    with left:
        col = sel.metric_col
        ns = data.national_series(b, sel, sel.state)
        ui.show_plot(charts.trend_chart(ns, col, sel.metric, sel.growth_basis, sel.granularity, sel.adjusted,
                                        f"{scope}: {sel.metric.lower()} and {sel.growth_basis} growth"), key="ov_trend")
    with right:
        ui.section("What the data says", "auto-generated for your current filters")
        for line in insights.auto_insights(sel, kp, sf, ns_all):
            ui.md(f'<div class="card" style="padding:10px 14px;margin-bottom:8px;font-size:.88rem">{line}</div>')

    c1, c2 = st.columns([1.5, 1])
    with c1:
        if sel.state == ALL:
            ui.show_plot(charts.rank_bar(sf, "state", sel.metric_col, sel.metric, sel.top_n,
                                         title=f"Top {sel.top_n} states by {sel.metric.lower()} ({sel.period_label})"), key="ov_rank")
        else:
            df = data.district_frame(b, sel)
            if len(df):
                ui.show_plot(charts.rank_bar(df, "district", sel.metric_col, sel.metric, sel.top_n,
                                             title=f"Top {sel.top_n} districts in {sel.state}"), key="ov_dist")
    with c2:
        t = b.tt
        t = data.in_regions(data.in_period(t, sel.year, sel.quarter), sel.regions)
        if sel.state != ALL:
            t = t[t["state"] == sel.state]
        g = t.groupby("trans_type", as_index=False)["txn_count"].sum()
        if len(g):
            ui.show_plot(charts.share_donut(g["trans_type"].tolist(), g["txn_count"].tolist(), "Payment mix by transaction count"), key="ov_mix")
    if sel.adjusted and sel.trans_type != ALL:
        ui.callout("Transaction-type figures cannot be adjusted for flagged districts, so they are shown from the raw data.")
