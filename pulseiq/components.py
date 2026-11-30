"""
pulseiq.components
==================
Reusable Streamlit building blocks: KPI cards with sparklines, section titles,
insight cards and version-tolerant wrappers around ``st.plotly_chart`` /
``st.dataframe`` (Streamlit renamed ``use_container_width`` -> ``width``).
"""
from __future__ import annotations

import html
from typing import Iterable

import pandas as pd
import streamlit as st

from pulseiq import config as cfg


# --------------------------------------------------------------------------
# Version-tolerant wrappers
# --------------------------------------------------------------------------
def show_plot(fig, key: str | None = None) -> None:
    """Render a Plotly figure full-width on any Streamlit version."""
    for kwargs in ({"width": "stretch", "theme": None}, {"use_container_width": True, "theme": None}, {}):
        try:
            st.plotly_chart(fig, key=key, **kwargs)
            return
        except Exception:  # noqa: BLE001 - try the next signature
            continue
    st.plotly_chart(fig)


def show_table(df: pd.DataFrame, height: int | None = None, **kwargs) -> None:
    """Render a DataFrame full-width, hiding the index."""
    extra = {"height": height} if height else {}
    for kw in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            st.dataframe(df, hide_index=True, **kw, **extra, **kwargs)
            return
        except Exception:  # noqa: BLE001
            continue


def md(html_str: str) -> None:
    st.markdown(html_str, unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Layout atoms
# --------------------------------------------------------------------------
def section(title: str, subtitle: str = "") -> None:
    md(f'<div class="section-title">{html.escape(title)}</div>'
       + (f'<div class="section-sub">{html.escape(subtitle)}</div>' if subtitle else ""))


def callout(text: str) -> None:
    md(f'<div class="callout">{text}</div>')


def hero(title: str, subtitle: str, pills: Iterable[tuple[str, str]] = ()) -> None:
    ph = "".join(f'<span class="pill {cls}">{html.escape(t)}</span>' for t, cls in pills)
    md(f'<div class="hero"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p><div style="margin-top:10px">{ph}</div></div>')


def sparkline_svg(values: list[float], color: str = cfg.PALETTE["cyan"], w: int = 150, h: int = 34) -> str:
    """Tiny inline SVG sparkline (no Plotly needed -> very fast)."""
    vals = [v for v in values if v is not None and v == v]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1.0
    pts = " ".join(f"{i * w / (len(vals) - 1):.1f},{h - 3 - (v - lo) / rng * (h - 6):.1f}" for i, v in enumerate(vals))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><polyline points="{pts}" fill="none" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def kpi_card(label: str, value: str, delta: float | None = None, delta_label: str = "",
             spark: list[float] | None = None, sub: str = "", invert: bool = False) -> str:
    """Return the HTML of one KPI card.  ``delta`` is a fraction (0.12 = +12 %)."""
    if delta is None:
        d_html = '<div class="dlt flat">&nbsp;</div>'
    else:
        up = delta >= 0
        good = up != invert
        arrow = "▲" if up else "▼"
        cls = "up" if good else "down"
        d_html = f'<div class="dlt {cls}">{arrow} {abs(delta) * 100:,.1f}% <span style="color:{cfg.PALETTE["muted"]};font-weight:500">{html.escape(delta_label)}</span></div>'
    sp = sparkline_svg(spark or []) if spark else ""
    sub_html = f'<div class="sub">{html.escape(sub)}</div>' if sub else ""
    return (f'<div class="kpi"><div class="lbl">{html.escape(label)}</div><div class="val">{html.escape(value)}</div>'
            f'{d_html}<div style="margin-top:4px">{sp}</div>{sub_html}</div>')


def kpi_row(cards: list[str]) -> None:
    cols = st.columns(len(cards))
    for c, h in zip(cols, cards):
        with c:
            md(h)


def insight_card(tag: str, title: str, evidence: str, why: str, sowhat: str, badges: list[tuple[str, str]]) -> None:
    """Narrative card: finding -> evidence -> why -> so-what, plus evidence-quality badges."""
    b = "".join(f'<span class="badge {cls}">{html.escape(t)}</span>' for t, cls in badges)
    md(f'<div class="card"><div class="tagline">{html.escape(tag)}</div><h4>{html.escape(title)}</h4>'
       f'<div style="font-size:.92rem;margin-bottom:6px">{evidence}</div>'
       f'<div class="why">{b}<b>Why:</b> {why}</div>'
       f'<div class="sowhat"><b>So what →</b> {sowhat}</div></div>')
