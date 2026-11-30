"""
PulseIQ - India's Digital Payments Intelligence
===============================================
Streamlit entry point.  Run with:   streamlit run app.py

Structure
    app.py                 page config, theme, routing (this file)
    pulseiq/               config, db, data, metrics, analysis, insights, charts, theme, components, sidebar
    views/                 one module per page, each exposing render(sel, bundle, facts)
    sql/                   schema + 38 analysis queries (also power the SQL Playground)
    etl/preprocess.py      CSV -> clean -> SQLite star schema -> Power BI CSVs
"""
from __future__ import annotations

import streamlit as st
from PIL import Image

from pulseiq import analysis, config as cfg, data, theme
from pulseiq.sidebar import render_sidebar

st.set_page_config(page_title=f"{cfg.APP_NAME} · {cfg.APP_TAGLINE}", page_icon=Image.open(cfg.ASSETS_DIR / "favicon.png"),
                   layout="wide", initial_sidebar_state="expanded")
st.markdown(theme.CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner="Computing headline facts…")
def get_facts() -> dict:
    """All headline numbers used by the Insights page (computed once, cached)."""
    return analysis.build_facts()


def main() -> None:
    page, sel = render_sidebar()
    bundle = data.load_bundle(sel.adjusted)
    facts = get_facts()

    # lazy imports keep start-up fast and isolate page errors
    if page.endswith("Executive Overview"):
        from views import overview as view
    elif page.endswith("Geo Explorer"):
        from views import geo as view
    elif page.endswith("Growth & Trends"):
        from views import trends as view
    elif page.endswith("Transaction Types"):
        from views import types as view
    elif page.endswith("Users & Devices"):
        from views import users as view
    elif page.endswith("Top Performers"):
        from views import top as view
    elif page.endswith("Compare States"):
        from views import compare as view
    elif page.endswith("Insights & Why"):
        from views import insights_page as view
    elif page.endswith("SQL Playground"):
        from views import sql_playground as view
    else:
        from views import guide as view

    try:
        view.render(sel, bundle, facts)
    except Exception as exc:  # noqa: BLE001 - show a friendly message, keep the app alive
        st.error(f"Something went wrong while rendering this page: {exc}")
        st.exception(exc)


main()
