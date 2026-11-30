"""
pulseiq.charts
==============
Plotly figure factories.  Every function takes DataFrames and returns a
``go.Figure`` - no Streamlit calls - so charts are reusable and testable.

Design rules applied everywhere
* the TITLE states the takeaway ("so-what"), the subtitle/axes give units
* money is shown in Indian units (crore / lakh crore), counts in B / Cr / L
* key events are ANNOTATED on the chart (COVID dip, data step-change ...)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from pulseiq import config as cfg
from pulseiq import metrics
from pulseiq.theme import AXIS, plotly_layout

P = cfg.PALETTE
SCALE = [[0.0, "#2A3563"], [0.35, "#7B5CFF"], [0.7, "#22D3EE"], [1.0, "#2DD4A8"]]
DIVERGING = [[0.0, "#FB7185"], [0.5, "#1B2447"], [1.0, "#2DD4A8"]]

MAP_STYLES = {
    "Dark": dict(land="#161E40", ocean="#0B0F1E", border="#3A4680", coast="#3A4680"),
    "Light": dict(land="#EEF1FF", ocean="#DDE6FF", border="#9AA4D6", coast="#9AA4D6"),
    "Terrain": dict(land="#2B3B2F", ocean="#10273A", border="#5C7A62", coast="#5C7A62"),
}

# Business events shown as annotations on quarterly time-series
EVENTS = {
    "2020 Q2": "COVID-19 lockdown:<br>only QoQ decline in 5 yrs",
    "2020 Q1": "UPI zero-MDR rule<br>(1 Jan 2020)",
}
DATA_FLAG_EVENT = ("2022 Q3", "Step-change in Hyderabad &<br>Chhindwara data (see Insights)")


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def scaled(col: str, s: pd.Series) -> tuple[pd.Series, str]:
    """Scale a series to a readable Indian unit and return (series, unit label)."""
    mx = float(np.nanmax(s.values)) if len(s) else 0
    if col == "txn_amount_cr":
        return (s / 1e5, "₹ lakh crore") if mx >= 1e5 else (s, "₹ crore")
    if col in ("txn_count", "users"):
        if mx >= 1e9:
            return s / 1e9, "billion"
        if mx >= 1e7:
            return s / 1e7, "crore"
        if mx >= 1e5:
            return s / 1e5, "lakh"
        return s, ""
    if col == "avg_ticket":
        return s, "₹ per transaction"
    return s, "per user / quarter"


def _finish(fig: go.Figure, title: str, height: int = 420, legend: bool = True) -> go.Figure:
    fig.update_layout(**plotly_layout(height, legend))
    fig.update_layout(title_text=title)
    fig.update_xaxes(**AXIS)
    fig.update_yaxes(**AXIS)
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    fig.update_layout(autosize=True)
    return fig


def _fmt(col: str, v: float) -> str:
    if col == "txn_amount_cr":
        return metrics.fmt_inr(v * cfg.CRORE)
    if col in ("txn_count", "users"):
        return metrics.fmt_count(v)
    if col == "avg_ticket":
        return f"₹{v:,.0f}"
    return f"{v:,.1f}"


# --------------------------------------------------------------------------
# 1. Trend (bars + growth line + event annotations)
# --------------------------------------------------------------------------
def trend_chart(ns: pd.DataFrame, col: str, label: str, basis: str = "YoY", granularity: str = "Quarterly",
                adjusted: bool = False, title: str | None = None) -> go.Figure:
    ns = ns.sort_values("period_index")
    y, unit = scaled(col, ns[col])
    lag = 1 if granularity == "Annual" else (4 if basis == "YoY" else 1)
    growth = ns[col].pct_change(lag)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=ns["period_label"], y=y, name=label, marker_color=P["violet"], opacity=0.9,
                         hovertemplate="%{x}<br>" + label + ": %{y:,.2f} " + unit + "<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=ns["period_label"], y=growth * 100, name=f"{'YoY' if lag == 4 or granularity == 'Annual' else 'QoQ'} growth %",
                             mode="lines+markers", line=dict(color=P["cyan"], width=2.5), marker=dict(size=6),
                             hovertemplate="%{x}<br>growth: %{y:,.1f}%<extra></extra>"), secondary_y=True)
    fig.update_yaxes(title_text=f"{label} ({unit})" if unit else label, secondary_y=False)
    fig.update_yaxes(title_text="growth %", secondary_y=True, showgrid=False)
    if granularity == "Quarterly":
        events = dict(EVENTS)
        if not adjusted:
            events[DATA_FLAG_EVENT[0]] = DATA_FLAG_EVENT[1]
        labels = set(ns["period_label"])
        for lab, txt in events.items():
            if lab in labels:
                yy = float(y[ns["period_label"] == lab].iloc[0])
                fig.add_annotation(x=lab, y=yy, text=txt, showarrow=True, arrowhead=2, arrowcolor=P["amber"],
                                   ax=0, ay=-55, font=dict(size=10, color=P["amber"]),
                                   bgcolor="rgba(19,26,51,.9)", bordercolor=P["amber"], borderwidth=1, borderpad=3)
    _finish(fig, title or f"{label}: trend and growth momentum", 440)
    fig.update_xaxes(type="category", tickangle=-45 if granularity == "Quarterly" else 0)
    return fig


# --------------------------------------------------------------------------
# 2. India bubble map
# --------------------------------------------------------------------------
def india_map(sf: pd.DataFrame, col: str, label: str, style: str = "Dark", label_top: int = 8,
              title: str | None = None, highlight: str | None = None) -> go.Figure:
    st_ = MAP_STYLES.get(style, MAP_STYLES["Dark"])
    d = sf.dropna(subset=["latitude", "longitude", col]).copy()
    fig = go.Figure()
    if d.empty:
        return _finish(fig, "No data for this selection", 560, False)
    vmax = max(float(d[col].max()), 1e-9)
    d["size"] = 7 + 46 * np.sqrt(d[col].clip(lower=0) / vmax)
    hover = [f"<b>{s}</b><br>{label}: {_fmt(col, v)}<br>Region: {r}<br>Share of value: {sh:.1f}%"
             for s, v, r, sh in zip(d["state"], d[col], d["region"], d["value_share_pct"])]
    line_w = [3 if s == highlight else 0.8 for s in d["state"]]
    line_c = [P["amber"] if s == highlight else "rgba(255,255,255,.7)" for s in d["state"]]
    fig.add_trace(go.Scattergeo(
        lat=d["latitude"], lon=d["longitude"], mode="markers", hovertext=hover, hoverinfo="text",
        marker=dict(size=d["size"], color=d[col], colorscale=SCALE, opacity=0.88, sizemode="diameter",
                    line=dict(width=line_w, color=line_c),
                    colorbar=dict(title=dict(text=label, font=dict(color=P["muted"])), thickness=12, len=0.55,
                                  tickfont=dict(color=P["muted"]))),
        name=label, showlegend=False))
    top = d.nlargest(label_top, col)
    fig.add_trace(go.Scattergeo(lat=top["latitude"], lon=top["longitude"], mode="text",
                                text=[metrics.pretty_state(s) for s in top["state"]], textposition="top center",
                                textfont=dict(size=10, color=P["text"] if style != "Light" else "#0B0F1E"),
                                hoverinfo="skip", showlegend=False))
    fig.update_geos(projection_type="mercator", lataxis_range=[6, 37.5], lonaxis_range=[67, 98.5],
                    showcountries=True, countrycolor=st_["border"], showland=True, landcolor=st_["land"],
                    showocean=True, oceancolor=st_["ocean"], showcoastlines=True, coastlinecolor=st_["coast"],
                    showframe=False, bgcolor="rgba(0,0,0,0)")
    _finish(fig, title or f"{label} by state - bubble size and colour show the metric", 600, False)
    fig.update_layout(margin=dict(l=0, r=0, t=48, b=0))
    return fig


# --------------------------------------------------------------------------
# 3. Rankings
# --------------------------------------------------------------------------
def rank_bar(df: pd.DataFrame, label_col: str, col: str, label: str, top_n: int = 10, highlight: str | None = None,
             title: str | None = None, ascending: bool = False) -> go.Figure:
    d = df.nsmallest(top_n, col) if ascending else df.nlargest(top_n, col)
    d = d.iloc[::-1]
    y, unit = scaled(col, d[col])
    colors = [P["amber"] if s == highlight else P["violet"] for s in d[label_col]]
    fig = go.Figure(go.Bar(
        x=y, y=[metrics.pretty_state(s) for s in d[label_col]], orientation="h", marker_color=colors,
        text=[_fmt(col, v) for v in d[col]], textposition="outside", textfont=dict(color=P["muted"]),
        hovertemplate="%{y}: %{text}<extra></extra>", cliponaxis=False))
    _finish(fig, title or f"Top {top_n} by {label}", 60 + 32 * len(d), False)
    fig.update_xaxes(title_text=unit, showgrid=True)
    fig.update_layout(margin=dict(l=125, r=85, t=60, b=55))
    fig.update_yaxes(automargin=True, tickfont=dict(size=11))
    return fig


def pareto_chart(t: pd.DataFrame, label_col: str = "state", top: int = 20) -> go.Figure:
    t = t.head(top)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=[metrics.pretty_state(s) for s in t[label_col]], y=t["share_pct"], name="Share of value %",
                         marker_color=[{"A": P["violet"], "B": P["cyan"], "C": P["muted"]}[c] for c in t["abc"]],
                         hovertemplate="%{x}: %{y:.1f}%<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=[metrics.pretty_state(s) for s in t[label_col]], y=t["cum_share_pct"], name="Cumulative %",
                             mode="lines+markers", line=dict(color=P["amber"], width=2.5)), secondary_y=True)
    fig.add_hline(y=80, line_dash="dot", line_color=P["rose"], secondary_y=True,
                  annotation_text="80% of value", annotation_font_color=P["rose"], annotation_position="bottom right")
    fig.update_yaxes(title_text="share of value (%)", secondary_y=False)
    fig.update_yaxes(title_text="cumulative (%)", range=[0, 105], secondary_y=True, showgrid=False)
    _finish(fig, "Pareto: a handful of states carry ~80% of India's digital-payment value", 440)
    fig.update_xaxes(tickangle=-40)
    return fig


# --------------------------------------------------------------------------
# 4. Mix, treemap, waterfall
# --------------------------------------------------------------------------
def type_mix_chart(ty: pd.DataFrame, share_col: str = "cshare", title: str | None = None) -> go.Figure:
    """Stacked columns of payment-type share by year (ty has year, trans_type, share_col)."""
    fig = go.Figure()
    order = [t for t in cfg.TRANS_TYPES if t in set(ty["trans_type"])]
    colors = dict(zip(cfg.TRANS_TYPES, [P["violet"], P["cyan"], P["amber"], P["pink"], P["muted"]]))
    for t in order:
        d = ty[ty["trans_type"] == t].sort_values("year")
        fig.add_trace(go.Bar(x=d["year"].astype(str), y=d[share_col] * 100, name=t, marker_color=colors[t],
                             text=[f"{v * 100:.0f}%" if v > 0.04 else "" for v in d[share_col]], textposition="inside",
                             hovertemplate=t + " %{x}: %{y:.1f}%<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(type="category")
    fig.update_yaxes(title_text="share (%)", range=[0, 100])
    return _finish(fig, title or "Merchant payments overtook P2P by volume as recharges faded", 420)


def treemap(sf: pd.DataFrame, col: str = "txn_amount_cr", label: str = "Transaction value") -> go.Figure:
    d = sf[sf[col] > 0]
    reg = d.groupby("region", as_index=False)[col].sum()
    ids = ["India"] + [f"r:{r}" for r in reg["region"]] + [f"s:{s}" for s in d["state"]]
    labels = ["India"] + list(reg["region"]) + [metrics.pretty_state(s) for s in d["state"]]
    parents = [""] + ["India"] * len(reg) + [f"r:{r}" for r in d["region"]]
    values = [float(d[col].sum())] + list(reg[col]) + list(d[col])
    fig = go.Figure(go.Treemap(ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
                               marker=dict(colorscale=SCALE, colors=values, line=dict(color=P["bg"], width=1)),
                               textinfo="label+percent root", hovertemplate="%{label}<br>" + label + ": %{value:,.0f}<extra></extra>"))
    fig.update_layout(coloraxis_showscale=False)
    _finish(fig, f"{label}: who holds the pie (region → state)", 520, False)
    fig.update_layout(margin=dict(l=0, r=0, t=48, b=0))
    return fig


def ticket_waterfall(dec: dict) -> go.Figure:
    fig = go.Figure(go.Waterfall(
        x=["2021 avg ticket", "Within-type price effect", "Mix shift to small merchant payments", "2022 avg ticket"],
        measure=["absolute", "relative", "relative", "total"],
        y=[dec["ticket_2021"], dec["within_effect"], dec["mix_effect"], dec["ticket_2022"]],
        text=[f"₹{dec['ticket_2021']:,.0f}", f"{dec['within_effect']:+,.0f}", f"{dec['mix_effect']:+,.0f}", f"₹{dec['ticket_2022']:,.0f}"],
        textposition="outside", connector=dict(line=dict(color=P["border"])),
        increasing=dict(marker=dict(color=P["mint"])), decreasing=dict(marker=dict(color=P["rose"])),
        totals=dict(marker=dict(color=P["violet"]))))
    fig.update_yaxes(title_text="₹ per transaction", range=[1400, 1900])
    return _finish(fig, f"Why average ticket fell: {dec['mix_share_of_decline'] * 100:.0f}% of the drop is mix, not smaller payments", 420, False)


# --------------------------------------------------------------------------
# 5. Users & devices
# --------------------------------------------------------------------------
def brand_share_chart(bshare: pd.DataFrame, highlight: str | None = None) -> go.Figure:
    d = bshare.sort_values("share_pct")
    colors = [P["amber"] if b == highlight else P["cyan"] for b in d["brand"]]
    fig = go.Figure(go.Bar(x=d["share_pct"], y=d["brand"], orientation="h", marker_color=colors,
                           text=[f"{v:.1f}%" for v in d["share_pct"]], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}% of users<extra></extra>", cliponaxis=False))
    fig.update_xaxes(title_text="share of registered users (%)")
    _finish(fig, "Android budget brands dominate the user base", 60 + 26 * len(d), False)
    fig.update_layout(margin=dict(l=10, r=50, t=48, b=10))
    return fig


def brand_trend_chart(bb: pd.DataFrame, brands: list[str]) -> go.Figure:
    """Share of users over time for the chosen brands (Q1 snapshots)."""
    d = bb[bb["quarter"] == 1].groupby(["year", "brand"], as_index=False)["user_count"].sum()
    d["share"] = 100 * d["user_count"] / d.groupby("year")["user_count"].transform("sum")
    fig = go.Figure()
    for b in brands:
        x = d[d["brand"] == b].sort_values("year")
        fig.add_trace(go.Scatter(x=x["year"].astype(str), y=x["share"], mode="lines+markers", name=b, line=dict(width=3)))
        if len(x):
            fig.add_annotation(x=str(int(x["year"].iloc[-1])), y=float(x["share"].iloc[-1]), text=f"{b} {x['share'].iloc[-1]:.1f}%",
                               showarrow=False, xanchor="left", xshift=8, font=dict(size=10, color=P["muted"]))
    fig.update_yaxes(title_text="share of users (%)")
    fig.update_xaxes(type="category")
    return _finish(fig, "Vivo, Realme and Oppo gained share; Xiaomi and Samsung ceded it", 400)


def engagement_scatter(sf: pd.DataFrame, label_n: int = 10) -> go.Figure:
    """Scale (users) vs engagement (txns/user), bubble = value; median lines make 4 strategic quadrants.
    X is log10(users) on a linear axis with hand-written ticks, so lines/annotations use one coordinate system."""
    d = sf.dropna(subset=["users", "txn_per_user"]).copy()
    d = d[d["users"] > 0]
    fig = go.Figure()
    if d.empty:
        return _finish(fig, "No data", 480, False)
    d["lx"] = np.log10(d["users"])
    mx, my = d["lx"].median(), d["txn_per_user"].median()
    for i, r in enumerate(list(d["region"].unique())):
        x = d[d["region"] == r]
        fig.add_trace(go.Scatter(
            x=x["lx"], y=x["txn_per_user"], mode="markers", name=r,
            marker=dict(size=8 + 40 * np.sqrt(x["txn_amount"] / d["txn_amount"].max()), color=cfg.COLORWAY[i % 10], opacity=.8,
                        line=dict(width=.8, color="white")),
            text=[metrics.pretty_state(s) for s in x["state"]], customdata=x["users"],
            hovertemplate="<b>%{text}</b><br>users: %{customdata:,.0f}<br>txns/user/qtr: %{y:.1f}<extra></extra>"))
    lab = d.nlargest(label_n, "txn_amount")
    fig.add_trace(go.Scatter(x=lab["lx"], y=lab["txn_per_user"], mode="text", text=[metrics.pretty_state(s) for s in lab["state"]],
                             textposition="top center", textfont=dict(size=10, color=P["text"]), hoverinfo="skip", showlegend=False))
    fig.add_vline(x=mx, line_dash="dot", line_color=P["border"])
    fig.add_hline(y=my, line_dash="dot", line_color=P["border"])
    xmin, xmax, ymax = d["lx"].min() - 0.1, d["lx"].max() + 0.1, d["txn_per_user"].max() * 1.05
    for (x, y, t, anchor, ya) in [(xmax, ymax, "STARS", "right", "top"), (xmax, 0, "SLEEPING GIANTS", "right", "bottom"),
                                  (xmin, ymax, "RISING NICHES", "left", "top"), (xmin, 0, "EARLY STAGE", "left", "bottom")]:
        fig.add_annotation(x=x, y=y, text=f"<b>{t}</b>", showarrow=False, xanchor=anchor, yanchor=ya, font=dict(size=11, color=P["amber"]))
    ticks = [(1e4, "10K"), (1e5, "1 L"), (1e6, "10 L"), (1e7, "1 Cr"), (5e7, "5 Cr")]
    ticks = [(v, t) for v, t in ticks if xmin <= np.log10(v) <= xmax]
    fig.update_xaxes(title_text="registered users (log scale)", tickvals=[np.log10(v) for v, _ in ticks], ticktext=[t for _, t in ticks],
                     range=[xmin, xmax])
    fig.update_yaxes(title_text="transactions per user per quarter", range=[0, ymax])
    return _finish(fig, "Scale vs engagement: where is the activation upside?", 520)


# --------------------------------------------------------------------------
# 6. Growth heatmap, rank movement, forecast, comparison
# --------------------------------------------------------------------------
def growth_heatmap(sy: pd.DataFrame, top_n: int = 20) -> go.Figure:
    """States x years heat-map of YoY value growth.  ``sy``: state, year, txn_amount."""
    piv = sy.pivot_table(index="state", columns="year", values="txn_amount", aggfunc="sum")
    order = piv[piv.columns.max()].sort_values(ascending=False).head(top_n).index
    g = piv.loc[order].pct_change(axis=1).drop(columns=piv.columns.min())
    g = g.clip(upper=5)
    fig = go.Figure(go.Heatmap(z=g.values * 100, x=[str(c) for c in g.columns], y=[metrics.pretty_state(s) for s in g.index],
                               colorscale=[[0, "#1B2447"], [.5, "#7B5CFF"], [1, "#2DD4A8"]], text=np.round(g.values * 100).astype("int"),
                               texttemplate="%{text}%", textfont=dict(size=10), colorbar=dict(title=dict(text="YoY %"), thickness=12),
                               hovertemplate="%{y} %{x}: %{z:.0f}% YoY<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    _finish(fig, "Growth decelerates everywhere as bases mature (YoY value growth, top states)", 120 + 24 * len(g), False)
    return fig


def rank_dumbbell(gt: pd.DataFrame, top_n: int = 12) -> go.Figure:
    """Rank 2018 -> 2022 for the biggest states.  gt: state, rank18, rank22."""
    d = gt.nsmallest(top_n, "rank22").sort_values("rank22")
    fig = go.Figure()
    for r in d.itertuples():
        col = P["mint"] if r.rank22 < r.rank18 else (P["rose"] if r.rank22 > r.rank18 else P["muted"])
        fig.add_trace(go.Scatter(x=[r.rank18, r.rank22], y=[metrics.pretty_state(r.state)] * 2, mode="lines+markers",
                                 line=dict(color=col, width=3), marker=dict(size=[8, 12], color=col), showlegend=False,
                                 hovertemplate=f"{r.state}: rank {int(r.rank18)} → {int(r.rank22)}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="rank by value (2018 ○ → 2022 ●)", autorange="reversed", dtick=2)
    return _finish(fig, "Who climbed the leaderboard 2018 → 2022", 80 + 34 * len(d), False)


def forecast_chart(ns: pd.DataFrame, scenarios: list[dict]) -> go.Figure:
    """Actuals + two projection scenarios (national quarterly value, ₹ lakh crore)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ns["period_label"], y=ns["txn_amount_cr"] / 1e5, name="Actual", mode="lines+markers",
                             line=dict(color=P["violet"], width=3)))
    last_lab, last_v = ns["period_label"].iloc[-1], ns["txn_amount_cr"].iloc[-1] / 1e5
    xs = [last_lab] + [s["period"] for s in scenarios]
    fig.add_trace(go.Scatter(x=xs, y=[last_v] + [s["momentum"] / 1e5 for s in scenarios], name="Momentum case (planning baseline)",
                             mode="lines+markers", line=dict(color=P["cyan"], dash="dash", width=2.5)))
    fig.add_trace(go.Scatter(x=xs, y=[last_v] + [s["trend"] / 1e5 for s in scenarios], name="Trend ceiling",
                             mode="lines+markers", line=dict(color=P["amber"], dash="dot", width=2.5)))
    fig.add_annotation(x=xs[-1], y=scenarios[-1]["trend"] / 1e5, text="Scenarios only - growth is decelerating,<br>treat the lower line as base case",
                       showarrow=True, ax=-60, ay=-30, font=dict(size=10, color=P["amber"]), bgcolor="rgba(19,26,51,.9)",
                       bordercolor=P["amber"], borderwidth=1)
    fig.update_yaxes(title_text="₹ lakh crore per quarter")
    fig.update_xaxes(type="category", tickangle=-45)
    return _finish(fig, "Outlook: two growth scenarios for the next four quarters", 440)


def compare_chart(a: pd.DataFrame, b: pd.DataFrame, name_a: str, name_b: str, col: str, label: str) -> go.Figure:
    fig = go.Figure()
    for d, n, c in ((a, name_a, P["violet"]), (b, name_b, P["cyan"])):
        y, unit = scaled(col, d[col])
        fig.add_trace(go.Scatter(x=d["period_label"], y=y, name=n, mode="lines+markers", line=dict(color=c, width=3)))
    fig.update_xaxes(type="category", tickangle=-45)
    fig.update_yaxes(title_text=unit)
    return _finish(fig, f"{label}: {name_a} vs {name_b}", 400)


def district_bars(d: pd.DataFrame, col: str, label: str, top_n: int = 10, title: str | None = None) -> go.Figure:
    return rank_bar(d, "district", col, label, top_n, title=title)


def share_donut(labels: list[str], values: list[float], title: str) -> go.Figure:
    total = sum(values)
    text = [f"{v / total:.1%}" if total > 0 and v / total >= 0.02 else "" for v in values]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=.62, sort=False,
        marker=dict(colors=cfg.COLORWAY, line=dict(color=P["bg"], width=2)),
        text=text, textinfo="text", textposition="inside",
        insidetextorientation="horizontal",
        hovertemplate="%{label}: %{percent:.3%}<extra></extra>"
    ))
    _finish(fig, title, 480)
    fig.update_layout(
        title=dict(x=0.5, xanchor="center", y=0.98, yanchor="top", font=dict(size=14)),
        margin=dict(l=20, r=20, t=65, b=120),
        legend=dict(orientation="h", x=0.5, xanchor="center",
                    y=-0.08, yanchor="top", font=dict(size=11)),
        uniformtext=dict(minsize=10, mode="hide"),
        autosize=True,
    )
    return fig


def integrity_chart(nat_raw: pd.DataFrame, nat_adj: pd.DataFrame) -> go.Figure:
    """QoQ value growth, raw vs adjusted, for 2021-2022 (shows the 2022 Q3 distortion)."""
    r = nat_raw[nat_raw["period_id"] >= 20211].copy()
    a = nat_adj[nat_adj["period_id"] >= 20211].copy()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=r["period_label"], y=r["txn_amount_cr_qoq"] * 100, name="Raw data", marker_color=P["violet"]))
    fig.add_trace(go.Bar(x=a["period_label"], y=a["txn_amount_cr_qoq"] * 100, name="Adjusted (excl. 2 flagged districts)", marker_color=P["cyan"]))
    fig.update_layout(barmode="group")
    fig.add_annotation(x="2022 Q3", y=float(r.loc[r["period_label"] == "2022 Q3", "txn_amount_cr_qoq"].iloc[0] * 100),
                       text=(f"Raw {r.loc[r['period_label'] == '2022 Q3', 'txn_amount_cr_qoq'].iloc[0] * 100:+.1f}% vs adjusted "
                             f"{a.loc[a['period_label'] == '2022 Q3', 'txn_amount_cr_qoq'].iloc[0] * 100:+.1f}%:<br>two districts drive the gap"),
                       showarrow=True, ax=-80, ay=-40,
                       font=dict(size=10, color=P["amber"]), bgcolor="rgba(19,26,51,.9)", bordercolor=P["amber"], borderwidth=1)
    fig.update_yaxes(title_text="QoQ value growth (%)")
    fig.update_xaxes(type="category")
    return _finish(fig, "Data integrity: one quarter's growth is mostly two districts", 400)
