"""Compare States - side-by-side scorecard and trend lines for any two states."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import charts, components as ui, data, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    ui.hero("Compare States", "Pick any two states / UTs for a head-to-head on scale, growth, engagement and payment mix.")
    states = sorted(b.dim["state"].tolist())
    c1, c2, c3 = st.columns([1, 1, 1])
    a = c1.selectbox("State A", states, index=states.index("Maharashtra"))
    z = c2.selectbox("State B", states, index=states.index("Karnataka"))
    metric = c3.selectbox("Compare on", ["Transaction Value", "Transaction Count", "Registered Users", "Avg Ticket Size", "Txns per User (per qtr)"])
    col = data.METRICS[metric][0]
    na = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Quarterly", "regions": []}), a)
    nz = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Quarterly", "regions": []}), z)
    ui.show_plot(charts.compare_chart(na, nz, a, z, col, metric), key="cmp_line")

    def card(state, ns):
        ann = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Annual", "regions": []}), state)
        last = ns.iloc[-1]
        return {"Value 2022 (₹ Cr)": round(ann["txn_amount_cr"].iloc[-1]), "Value CAGR 2018→22 %": round(100 * (metrics.cagr(ann["txn_amount_cr"].iloc[0], ann["txn_amount_cr"].iloc[-1], 4) or 0), 1),
                "Transactions 2022": metrics.fmt_count(ann["txn_count"].iloc[-1]), "Users (2022 Q4)": metrics.fmt_count(last["users"]),
                "Txns / user / qtr (2022 Q4)": round(last["txn_per_user"], 1), "Avg ticket ₹ (2022)": round(ann["avg_ticket"].iloc[-1])}
    ui.show_table(pd.DataFrame({"Metric": list(card(a, na).keys()), a: list(card(a, na).values()), z: list(card(z, nz).values())}).astype(str))
    m1, m2 = st.columns(2)
    for cc, s in ((m1, a), (m2, z)):
        t = b.tt[(b.tt["state"] == s) & (b.tt["year"] == (sel.year or 2022))]
        g = t.groupby("trans_type", as_index=False)["txn_count"].sum()
        with cc:
            ui.show_plot(charts.share_donut(g["trans_type"].tolist(), g["txn_count"].tolist(), f"{s}: payment mix ({sel.year or 2022})"), key=f"cmp_mix_{s}")
    if {"Telangana", "Madhya Pradesh"} & {a, z} and not sel.adjusted:
        ui.callout("Telangana and Madhya Pradesh include two flagged districts (Hyderabad, Chhindwara). Switch <i>Data view</i> to Adjusted for like-for-like.")
