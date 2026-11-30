"""
pulseiq.sidebar
===============
Builds the global filter panel and returns a ``Selection``.

THE 13 INTERACTIVE DROPDOWNS (the brief required >= 10)
   1 Year            2 Quarter          3 State            4 District
   5 Region(s)       6 Transaction type 7 Metric           8 Device brand
   9 Top-N           10 Growth basis    11 Trend granularity
   12 Map style      13 Data view (raw / adjusted)
"""
from __future__ import annotations

import streamlit as st

from pulseiq import config as cfg
from pulseiq import data
from pulseiq.data import ALL, METRICS, Selection
from pulseiq.theme import logo_svg

PAGES = [
    "🏠 Executive Overview", "🗺️ Geo Explorer", "📈 Growth & Trends", "💳 Transaction Types",
    "📱 Users & Devices", "🏆 Top Performers", "⚖️ Compare States", "🧠 Insights & Why",
    "🧪 SQL Playground", "📋 Project Guide",
]


def render_sidebar() -> tuple[str, Selection]:
    sb = st.sidebar
    sb.markdown(
        f'<div class="brand">{logo_svg(46)}<div><div class="name">Pulse<span>IQ</span></div>'
        f'<div class="tag">{cfg.APP_TAGLINE}</div></div></div>', unsafe_allow_html=True)
    page = sb.radio("Navigate", PAGES, label_visibility="collapsed")

    dim = data._load("dim_state")
    states = sorted(dim["state"].tolist())
    regions = sorted(dim["region"].unique().tolist())
    brands = sorted(data._load("v_brand_quarter")["brand"].unique().tolist())
    types = [t for t in cfg.TRANS_TYPES]

    with sb.expander("⏱ Time", expanded=True):
        y = st.selectbox("1 · Year", ["All years"] + cfg.YEARS, index=len(cfg.YEARS), help="Flows are summed; users use the latest quarter.")
        q = st.selectbox("2 · Quarter", ["All quarters", 1, 2, 3, 4], format_func=lambda v: v if isinstance(v, str) else f"Q{v}")
    with sb.expander("🌏 Geography", expanded=True):
        s = st.selectbox("3 · State / UT", [ALL] + states, format_func=lambda v: "All India" if v == ALL else v)
        d_opts = [ALL]
        if s != ALL:
            dd = data._load_district(False)
            d_opts += sorted(dd.loc[dd["state"] == s, "district"].unique().tolist())
        d = st.selectbox("4 · District", d_opts, format_func=lambda v: "All districts" if v == ALL else v, disabled=(s == ALL))
        r = st.multiselect("5 · Region(s)", regions, placeholder="All regions")
    with sb.expander("💳 Metric & segment", expanded=True):
        t = st.selectbox("6 · Transaction type", [ALL] + types, format_func=lambda v: "All types" if v == ALL else v)
        m = st.selectbox("7 · Map / ranking metric", list(METRICS.keys()))
        b = st.selectbox("8 · Device brand (Users page)", [ALL] + brands, format_func=lambda v: "All brands" if v == ALL else v)
    with sb.expander("⚙️ Display", expanded=False):
        n = st.selectbox("9 · Top-N", [5, 10, 15, 20], index=1)
        gb = st.selectbox("10 · Growth basis", ["YoY", "QoQ"])
        gr = st.selectbox("11 · Trend granularity", ["Quarterly", "Annual"])
        ms = st.selectbox("12 · Map style", ["Dark", "Light", "Terrain"])
        dv = st.selectbox("13 · Data view", ["Raw data", "Adjusted (excl. 2 flagged districts)"],
                          help="Adjusted removes Hyderabad & Chhindwara in ALL periods (see Insights → Data integrity). "
                               "Transaction-type, brand and top-leaderboard views are not adjustable.")
    sb.caption("Data: PhonePe Pulse · 2018-2022 · 36 states/UTs · built with SQLite + Streamlit")

    sel = Selection(
        year=None if y == "All years" else int(y), quarter=None if q == "All quarters" else int(q),
        state=s, district=d, regions=list(r), trans_type=t, metric=m, brand=b, top_n=int(n),
        growth_basis=gb, granularity=gr, map_style=ms, adjusted=dv.startswith("Adjusted"))
    return page, sel
