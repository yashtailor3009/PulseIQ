"""Transaction Types - mix shift, ticket size, merchant adoption, category leaders."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pulseiq import charts, components as ui, config as cfg, data, metrics
from pulseiq.data import ALL


def _type_year(b, sel):
    t = data.in_regions(b.tt, sel.regions)
    if sel.state != ALL:
        t = t[t["state"] == sel.state]
    ty = t.groupby(["year", "trans_type"], as_index=False)[["txn_count", "txn_amount"]].sum()
    ty["cshare"] = ty["txn_count"] / ty.groupby("year")["txn_count"].transform("sum")
    ty["vshare"] = ty["txn_amount"] / ty.groupby("year")["txn_amount"].transform("sum")
    ty["ticket"] = ty["txn_amount"] / ty["txn_count"]
    return ty


def render(sel, b, F):
    scope = sel.state if sel.state != ALL else "India"
    ui.hero("Transaction Types", f"How {scope} pays: P2P transfers, merchant payments, recharges & bills, financial services.",
            [("Type data is always raw", "warn" if sel.adjusted else "")])
    ty = _type_year(b, sel)
    tab1, tab2, tab3 = st.tabs(["🔀 Mix shift", "💰 Ticket size", "🏪 Merchant adoption & leaders"])
    with tab1:
        basis = st.radio("Share of", ["Transaction count", "Transaction value"], horizontal=True)
        col = "cshare" if basis.endswith("count") else "vshare"
        ui.show_plot(charts.type_mix_chart(ty, col, f"{scope}: share of {basis.lower()} by payment type"), key="ty_mix")
        t22 = ty[ty["year"] == 2022].set_index("trans_type")
        t18 = ty[ty["year"] == 2018].set_index("trans_type")
        rows = []
        for t in cfg.TRANS_TYPES:
            if t in t22.index and t in t18.index:
                rows.append(dict(Type=t, **{"2018 count share %": round(t18.loc[t, "cshare"] * 100, 1), "2022 count share %": round(t22.loc[t, "cshare"] * 100, 1),
                                            "2022 value share %": round(t22.loc[t, "vshare"] * 100, 1),
                                            "Count CAGR %": round(100 * (metrics.cagr(t18.loc[t, "txn_count"], t22.loc[t, "txn_count"], 4) or 0), 1)}))
        ui.show_table(pd.DataFrame(rows))
        ui.callout("Merchant payments overtook P2P by transaction <b>count</b> in 2021, but P2P still carries ~78% of <b>value</b> - the two types play different economic roles.")
    with tab2:
        fig = go.Figure()
        for i, t in enumerate(cfg.TRANS_TYPES[:3]):
            d = ty[ty["trans_type"] == t].sort_values("year")
            fig.add_trace(go.Scatter(x=d["year"].astype(str), y=d["ticket"], mode="lines+markers", name=t, line=dict(width=3)))
        fig.update_yaxes(title_text="₹ per transaction")
        fig.update_xaxes(type="category")
        ui.show_plot(charts._finish(fig, "P2P tickets are ~6× merchant tickets: P2P carries the value, merchants the frequency", 400), key="ty_ticket")
        ui.show_plot(charts.ticket_waterfall(F["ticket_decomp"]), key="ty_wf")
        ui.callout("A falling <i>blended</i> ticket is not a sign of weaker spending - it is the arithmetic of more small merchant payments.")
    with tab3:
        t = b.tt
        t = data.in_regions(data.in_period(t, sel.year or 2022, sel.quarter), sel.regions)
        mv = t.groupby(["state", "trans_type"])["txn_amount"].sum().unstack().fillna(0)
        share = (mv.get("Merchant payments", 0) / mv.sum(axis=1)).dropna().sort_values(ascending=False)
        share = share[mv.sum(axis=1) > 5e9]
        c1, c2 = st.columns(2)
        with c1:
            d = pd.DataFrame({"state": share.index, "v": share.values * 100})
            ui.show_plot(charts.rank_bar(d, "state", "v", "Merchant share of value %", sel.top_n, title=f"Highest merchant-payment share of value ({sel.year or 2022})"), key="ty_m_top")
        with c2:
            ui.show_plot(charts.rank_bar(d, "state", "v", "Merchant share of value %", sel.top_n, ascending=True, title="Lowest merchant-payment share → onboarding opportunity"), key="ty_m_low")
        lead = F["type_leaders"]
        ui.section("Category leaders (2022 value)", "the state with the highest value in each payment type")
        ui.show_table(pd.DataFrame([dict(Type=k, Leader=v, **{"Value ₹ Cr": round(F["type_leaders_value_cr"][k])}) for k, v in lead.items()]))
