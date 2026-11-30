"""Insights & Why - curated deep-dive cards, data-integrity analysis, recommendations."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pulseiq import charts, components as ui, data, insights


def render(sel, b, F):
    ui.hero("Insights & Why", "Every finding is paired with evidence, the likely reason, and a recommended action. "
            "Badges tell you how strong the explanation is.", [("Data-backed = proven here", "ok"), ("External context = industry knowledge", "warn"), ("Hypothesis = to be tested", "")])
    tab1, tab2, tab3 = st.tabs(["💡 Key insights (13)", "🛡️ Data integrity", "✅ Recommendations"])
    with tab1:
        for c in insights.curated(F):
            ui.insight_card(c["tag"], c["title"], c["evidence"], c["why"], c["sowhat"], c["badges"])
    with tab2:
        I = F["integrity"]
        ui.section("The 2022 Q3 step-change", "How we found it, how big it is, and how the dashboard handles it")
        c = st.columns(4)
        c[0].markdown(ui.kpi_card("QoQ value growth 2022 Q3 (raw)", f"{I['qoq_value_raw'] * 100:+.1f}%", sub="all districts"), unsafe_allow_html=True)
        c[1].markdown(ui.kpi_card("… adjusted", f"{I['qoq_value_adj'] * 100:+.1f}%", sub="excl. Hyderabad & Chhindwara"), unsafe_allow_html=True)
        c[2].markdown(ui.kpi_card("Share of Q3 increase from 2 districts", f"{I['share_of_q3_increase'] * 100:.0f}%"), unsafe_allow_html=True)
        c[3].markdown(ui.kpi_card("Telangana rank", f"#{I['telangana_rank_raw']} → #{I['telangana_rank_adj']}", sub="raw → adjusted (2022)"), unsafe_allow_html=True)
        raw = data.national_series(data.load_bundle(False), data.Selection(), None)
        adj = data.national_series(data.load_bundle(True), data.Selection(), None)
        ui.show_plot(charts.integrity_chart(raw, adj), key="ig_chart")
        ui.callout("<b>Detection rule:</b> a district-quarter whose transactions rise ≥1.8× while registered users grow &lt;25% (base ≥5M txns). "
                   "Organic adoption moves users and usage together - a pure usage spike is a red flag. Run <code>Q36</code> in the SQL Playground to reproduce it.")
        sc = pd.DataFrame(F["step_changes"])
        sc["tx"] = sc["tx"].round(2); sc["ux"] = sc["ux"].round(2); sc["added_cr"] = sc["added_cr"].round(0)
        sc.columns = ["State", "District", "Quarter", "Txn multiple", "User multiple", "Value added ₹ Cr"]
        ui.section("Detected step-changes", "the top two are excluded in the Adjusted view; others show the same signature at smaller scale")
        ui.show_table(sc)
        ui.show_table(b.flagged.rename(columns={"state": "State", "district": "District", "reason": "Why flagged"}))
        ui.callout("<b>What we do NOT claim:</b> that these numbers are wrong - only that they are inconsistent with the user base and should be confirmed with the data owner. "
                   "The Adjusted view removes both districts in <i>all</i> periods so growth rates stay like-for-like.")
    with tab3:
        for r in insights.recommendations(F):
            ui.md(f'<div class="card"><div class="tagline">Priority {r["priority"]}</div><h4>{r["action"]}</h4>'
                  f'<div class="why">{r["detail"]}</div><div class="sowhat"><b>KPI to track →</b> {r["kpi"]}</div></div>')
