"""Growth & Trends - trend lines, YoY heat-map, CAGR leaderboard, outlook scenarios."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pulseiq import charts, components as ui, data, metrics
from pulseiq.data import ALL


def render(sel, b, F):
    scope = sel.state if sel.state != ALL else "India"
    ui.hero("Growth & Trends", f"Compound growth, YoY momentum and the outlook for {scope}.", [(sel.growth_basis + " basis", ""), (sel.granularity, "")])
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend & momentum", "🔥 YoY heat-map", "🚀 CAGR leaderboard", "🔮 Outlook"])
    with tab1:
        ns = data.national_series(b, sel, sel.state)
        ann = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Annual"}), sel.state)
        if len(ann) >= 5:
            c = st.columns(4)
            for cc, (lab, k, yrs) in zip(c, [("Value CAGR", "txn_amount_cr", 4), ("Transactions CAGR", "txn_count", 4), ("Users CAGR", "users", 4), ("Ticket-size CAGR", "avg_ticket", 4)]):
                cc.markdown(ui.kpi_card(lab + " 2018→22", metrics.fmt_pct(metrics.cagr(float(ann[k].iloc[0]), float(ann[k].iloc[-1]), yrs), 1, False), sub="compound annual rate"), unsafe_allow_html=True)
        ui.show_plot(charts.trend_chart(ns, sel.metric_col, sel.metric, sel.growth_basis, sel.granularity, sel.adjusted,
                                        f"{scope}: {sel.metric.lower()} - growth is slowing as the base matures"), key="tr_trend")
        show = ns[["period_label", "txn_amount_cr", "txn_count", "users", "avg_ticket", "txn_per_user"]].copy()
        show["value_yoy_%"] = (ns["txn_amount_cr"].pct_change(1 if sel.granularity == "Annual" else 4) * 100).round(1)
        show["value_qoq_%"] = (ns["txn_amount_cr"].pct_change() * 100).round(1) if sel.granularity == "Quarterly" else None
        show = show.round(2)
        show.columns = ["Period", "Value ₹ Cr", "Transactions", "Users", "Avg ticket ₹", "Txns/user", "Value YoY %", "Value QoQ %"]
        with st.expander("📄 Data table"):
            ui.show_table(show)
    with tab2:
        f = data.in_regions(data.flows_with_type(b, sel.trans_type), sel.regions)
        sy = f.groupby(["state", "year"], as_index=False)["txn_amount"].sum()
        ui.show_plot(charts.growth_heatmap(sy, max(sel.top_n, 12)), key="tr_heat")
        ui.callout("Reading guide: every state's growth cools year by year; the brighter cells in 2019 reflect tiny 2018 bases, not superior performance.")
    with tab3:
        gt = data.state_growth_table(b, sel)
        c1, c2 = st.columns([1.1, 1])
        with c1:
            g = gt.dropna(subset=["cagr"]).copy()
            g["cagr_pct"] = g["cagr"] * 100
            gg = g.nlargest(sel.top_n, "cagr_pct").iloc[::-1]
            fig = go.Figure(go.Bar(x=gg["cagr_pct"], y=[metrics.pretty_state(s) for s in gg["state"]], orientation="h",
                                   marker_color="#22D3EE", text=[f"{v:.0f}%" for v in gg["cagr_pct"]],
                                   textposition="outside", cliponaxis=False))
            charts._finish(fig, f"Fastest-growing states: value CAGR 2018→2022 (top {sel.top_n})", 60 + 32 * len(gg), False)
            fig.update_xaxes(title_text="CAGR %")
            ui.show_plot(fig, key="tr_cagr_bar")
            ui.callout("Small bases inflate CAGR (e.g. island UTs). Compare with the rank movement on the right before drawing conclusions.")
        with c2:
            f2 = data.in_regions(data.flows_with_type(b, sel.trans_type), sel.regions)
            pv = f2.groupby(["state", "year"])["txn_amount"].sum().unstack()
            rk = pd.DataFrame({"state": pv.index, "rank18": pv[2018].rank(ascending=False).values,
                               "rank22": pv[2022].rank(ascending=False).values})
            ui.show_plot(charts.rank_dumbbell(rk, 12), key="tr_rank")
        t = gt.copy()
        t["cagr"] = (t["cagr"] * 100).round(1)
        t["yoy"] = (t["yoy"] * 100).round(1)
        t = t.round(1).sort_values("value_2022_cr", ascending=False)
        t.columns = ["State", "Region", "Value 2018 ₹ Cr", "Value 2022 ₹ Cr", "CAGR %", f"YoY % ({sel.year or 2022})"]
        ui.section("State growth table", "sorted by 2022 value")
        ui.show_table(t, height=380)
    with tab4:
        ns_q = data.national_series(b, data.Selection(**{**sel.__dict__, "granularity": "Quarterly", "state": ALL}), ALL)
        ui.show_plot(charts.forecast_chart(ns_q, F["forecast"]["scenarios"]), key="tr_fc")
        fc = F["forecast"]["scenarios"][-1]
        ui.callout(f"<b>Method:</b> momentum case compounds the last-4-quarter average QoQ growth ({F['forecast']['momentum_qoq'] * 100:.1f}%); trend ceiling fits a log-linear trend on the last 8 quarters ({F['forecast']['trend_qoq'] * 100:.1f}%/qtr). "
                   f"2023 Q4 range: ₹{fc['momentum'] / 1e5:.1f}-{fc['trend'] / 1e5:.1f} lakh cr. Illustrative scenarios (all-India, all types, raw data) - not a guarantee.")
