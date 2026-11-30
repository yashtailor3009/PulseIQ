"""
pulseiq.data
============
Data-access + selection logic for the dashboard.

Responsibilities
* load the SQL views into (cached) DataFrames -> ``DataBundle``
* turn the sidebar choices (``Selection``) into filtered state / district frames
* compute KPI blocks and prior-period comparisons

Streamlit is imported lazily so this module (and its tests) run without it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from pulseiq import config as cfg
from pulseiq import db, metrics

try:  # caching decorator is a no-op when Streamlit is absent (tests, reports)
    import streamlit as st
    _cache_data: Callable = st.cache_data(show_spinner=False)
except Exception:  # pragma: no cover
    def _cache_data(fn):  # type: ignore[misc]
        return fn

ALL = "All"

# metric label -> (dataframe column, kind, short unit)
METRICS: dict[str, tuple[str, str, str]] = {
    "Transaction Value": ("txn_amount_cr", "money", "₹ Cr"),
    "Transaction Count": ("txn_count", "count", "txns"),
    "Registered Users": ("users", "count", "users"),
    "Avg Ticket Size": ("avg_ticket", "inr", "₹ / txn"),
    "Txns per User (per qtr)": ("txn_per_user", "ratio", "txns / user"),
}


# --------------------------------------------------------------------------
# Selection (all sidebar controls in ONE immutable-ish object)
# --------------------------------------------------------------------------
@dataclass
class Selection:
    year: int | None = 2022            # None => all years
    quarter: int | None = None         # None => all quarters
    state: str = ALL
    district: str = ALL
    regions: list[str] = field(default_factory=list)   # empty => all regions
    trans_type: str = ALL
    metric: str = "Transaction Value"
    brand: str = ALL
    top_n: int = 10
    growth_basis: str = "YoY"          # 'YoY' | 'QoQ'
    granularity: str = "Quarterly"     # 'Quarterly' | 'Annual'
    map_style: str = "Dark"
    adjusted: bool = False             # exclude flagged districts

    @property
    def metric_col(self) -> str:
        return METRICS[self.metric][0]

    @property
    def metric_kind(self) -> str:
        return METRICS[self.metric][1]

    @property
    def period_label(self) -> str:
        y = "2018-2022" if self.year is None else str(self.year)
        return y if self.quarter is None else f"{y} Q{self.quarter}"


@dataclass
class DataBundle:
    sq: pd.DataFrame       # state x quarter (raw or adjusted)
    tt: pd.DataFrame       # state x quarter x type  (always raw)
    bb: pd.DataFrame       # state x quarter x brand (always raw)
    dq: pd.DataFrame       # district x quarter (raw or adjusted)
    top: pd.DataFrame      # PhonePe top-district leaderboards
    dim: pd.DataFrame      # dim_state
    flagged: pd.DataFrame  # flagged districts register
    adjusted: bool = False


# --------------------------------------------------------------------------
# Loading (cached)
# --------------------------------------------------------------------------
@_cache_data
def _load(view: str, adjusted_key: str = "") -> pd.DataFrame:
    con = db.get_connection()
    try:
        return db.read_sql(con, f"SELECT * FROM {view}")
    finally:
        con.close()


@_cache_data
def _load_district(adjusted: bool) -> pd.DataFrame:
    con = db.get_connection()
    try:
        sql = "SELECT * FROM v_district_quarter"
        if adjusted:
            sql += (" WHERE NOT EXISTS (SELECT 1 FROM dq_flagged_district f JOIN dim_state s "
                    "ON s.state_id = f.state_id WHERE s.state = v_district_quarter.state "
                    "AND f.district = v_district_quarter.district)")
        return db.read_sql(con, sql)
    finally:
        con.close()


def load_bundle(adjusted: bool = False) -> DataBundle:
    """Load every table the dashboard needs."""
    sq = _load("v_state_quarter_adj" if adjusted else "v_state_quarter")
    sq = sq.rename(columns={"registered_users": "users", "avg_ticket_inr": "avg_ticket"})
    tt = _load("v_trans_type_quarter")
    bb = _load("v_brand_quarter")
    dq = _load_district(adjusted).rename(columns={"registered_users": "users"})
    top = _load("v_top_districts")
    dim = _load("dim_state")
    flagged = _flagged()
    return DataBundle(sq, tt, bb, dq, top, dim, flagged, adjusted)


@_cache_data
def _flagged() -> pd.DataFrame:
    con = db.get_connection()
    try:
        return db.read_sql(con, "SELECT s.state, f.district, f.reason FROM dq_flagged_district f "
                                "JOIN dim_state s ON s.state_id = f.state_id")
    finally:
        con.close()


# --------------------------------------------------------------------------
# Filtering helpers
# --------------------------------------------------------------------------
def in_period(df: pd.DataFrame, year: int | None, quarter: int | None) -> pd.DataFrame:
    """Rows inside the selected year / quarter (None = no restriction)."""
    m = pd.Series(True, index=df.index)
    if year is not None:
        m &= df["year"] == year
    if quarter is not None:
        m &= df["quarter"] == quarter
    return df[m]


def in_regions(df: pd.DataFrame, regions: list[str]) -> pd.DataFrame:
    return df[df["region"].isin(regions)] if regions else df


def flows_with_type(b: DataBundle, trans_type: str) -> pd.DataFrame:
    """State x quarter frame whose txn_count / txn_amount are restricted to one
    transaction type (users are unaffected).  ``ALL`` returns ``b.sq`` as is."""
    if trans_type == ALL:
        return b.sq
    t = (b.tt[b.tt["trans_type"] == trans_type]
         .groupby(["state", "period_id"], as_index=False)[["txn_count", "txn_amount"]].sum())
    base = b.sq.drop(columns=["txn_count", "txn_amount", "txn_amount_cr", "avg_ticket", "txn_per_user"])
    out = base.merge(t, on=["state", "period_id"], how="left").fillna({"txn_count": 0, "txn_amount": 0})
    out["txn_amount_cr"] = out["txn_amount"] / cfg.CRORE
    out["avg_ticket"] = out["txn_amount"] / out["txn_count"].replace(0, np.nan)
    out["txn_per_user"] = out["txn_count"] / out["users"]
    return out


# --------------------------------------------------------------------------
# Aggregations
# --------------------------------------------------------------------------
def state_frame(b: DataBundle, sel: Selection, year=..., quarter=...) -> pd.DataFrame:
    """One row per state for the selected period (+ region filter).

    Flows (count, amount) are summed over the selected quarters.  Registered
    users are a cumulative snapshot, so we take the LAST quarter of the window.
    ``txn_per_user`` is the average transactions per user *per quarter*
    (sum of counts / sum of quarterly user snapshots)."""
    y = sel.year if year is ... else year
    q = sel.quarter if quarter is ... else quarter
    f = in_regions(in_period(flows_with_type(b, sel.trans_type), y, q), sel.regions)
    if f.empty:
        return pd.DataFrame(columns=["state", "region", "latitude", "longitude", "txn_count", "txn_amount",
                                     "txn_amount_cr", "users", "avg_ticket", "txn_per_user", "value_share_pct"])
    last = f.sort_values("period_id").groupby("state")["users"].last()
    g = f.groupby(["state", "region", "latitude", "longitude"], as_index=False).agg(
        txn_count=("txn_count", "sum"), txn_amount=("txn_amount", "sum"), user_qsum=("users", "sum"))
    g["users"] = g["state"].map(last)
    g["txn_amount_cr"] = g["txn_amount"] / cfg.CRORE
    g["avg_ticket"] = g["txn_amount"] / g["txn_count"].replace(0, np.nan)
    g["txn_per_user"] = g["txn_count"] / g["user_qsum"]
    g["value_share_pct"] = 100 * g["txn_amount"] / g["txn_amount"].sum()
    return g.drop(columns="user_qsum")


def national_series(b: DataBundle, sel: Selection, scope_state: str | None = None) -> pd.DataFrame:
    """Quarterly (or annual) time-series for India - or for one state - honouring
    the region and transaction-type filters.  Adds QoQ / YoY growth columns."""
    f = in_regions(flows_with_type(b, sel.trans_type), sel.regions)
    if scope_state and scope_state != ALL:
        f = f[f["state"] == scope_state]
    q = f.groupby(["period_id", "year", "quarter", "period_label", "period_index"], as_index=False).agg(
        txn_count=("txn_count", "sum"), txn_amount=("txn_amount", "sum"), users=("users", "sum"))
    q["txn_amount_cr"] = q["txn_amount"] / cfg.CRORE
    q["avg_ticket"] = q["txn_amount"] / q["txn_count"].replace(0, np.nan)
    q["txn_per_user"] = q["txn_count"] / q["users"]
    q = metrics.add_growth(q, "txn_amount_cr")
    q = metrics.add_growth(q, "txn_count")
    q = metrics.add_growth(q, "users")
    if sel.granularity == "Annual":
        a = q.groupby("year", as_index=False).agg(
            txn_count=("txn_count", "sum"), txn_amount=("txn_amount", "sum"),
            users=("users", "last"),            # year-end snapshot
            user_qsum=("users", "sum"))         # for per-quarter engagement
        a["txn_amount_cr"] = a["txn_amount"] / cfg.CRORE
        a["avg_ticket"] = a["txn_amount"] / a["txn_count"]
        a["txn_per_user"] = a["txn_count"] / a["user_qsum"]   # avg txns per user per quarter
        a["period_label"] = a["year"].astype(str)
        a["period_id"] = a["year"]
        a["period_index"] = np.arange(1, len(a) + 1)
        a = a.drop(columns="user_qsum")
        for c in ("txn_amount_cr", "txn_count", "users"):
            a[f"{c}_yoy"] = a[c].pct_change()
            a[f"{c}_qoq"] = np.nan
        return a
    return q


def prior_period(sel: Selection) -> tuple[int | None, int | None] | None:
    """(year, quarter) to compare the selection against, or None."""
    if sel.year is None:
        return None
    if sel.quarter is None:
        return (sel.year - 1, None) if sel.year > min(cfg.YEARS) else None
    if sel.growth_basis == "QoQ":
        if sel.quarter == 1:
            return (sel.year - 1, 4) if sel.year > min(cfg.YEARS) else None
        return (sel.year, sel.quarter - 1)
    return (sel.year - 1, sel.quarter) if sel.year > min(cfg.YEARS) else None


def kpis(b: DataBundle, sel: Selection) -> dict:
    """Headline KPI block (current vs prior period) for the sidebar scope."""
    def block(y, q):
        s = state_frame(b, sel, y, q)
        if sel.state != ALL:
            s = s[s["state"] == sel.state]
        if s.empty:
            return None
        cnt, amt = s["txn_count"].sum(), s["txn_amount"].sum()
        users = s["users"].sum()
        uq = (s["txn_count"] / s["txn_per_user"]).sum()      # sum of quarterly user snapshots
        return dict(txn_count=cnt, txn_amount=amt, users=users,
                    avg_ticket=amt / cnt if cnt else np.nan,
                    txn_per_user=cnt / uq if uq else np.nan)
    cur = block(sel.year, sel.quarter)
    pp = prior_period(sel)
    prev = block(*pp) if pp else None
    out = dict(cur=cur, prev=prev, delta={}, prior=pp)
    if cur and prev:
        for k in cur:
            out["delta"][k] = metrics.pct_change(cur[k], prev[k])
    return out


def district_frame(b: DataBundle, sel: Selection, state: str | None = None) -> pd.DataFrame:
    """One row per district for the selected period."""
    d = in_regions(in_period(b.dq, sel.year, sel.quarter), sel.regions)
    st_ = state if state is not None else (sel.state if sel.state != ALL else None)
    if st_:
        d = d[d["state"] == st_]
    if d.empty:
        return d
    last = d.sort_values("period_id").groupby(["state", "district"])["users"].last()
    g = d.groupby(["state", "district"], as_index=False).agg(
        txn_count=("txn_count", "sum"), txn_amount=("txn_amount", "sum"))
    uq = d.groupby(["state", "district"])["users"].sum()          # sum of quarterly snapshots
    g["users"] = [last.get((s, x)) for s, x in zip(g["state"], g["district"])]
    g["txn_per_user"] = [c / uq.get((s, x)) if uq.get((s, x)) else np.nan
                         for s, x, c in zip(g["state"], g["district"], g["txn_count"])]
    g["txn_amount_cr"] = g["txn_amount"] / cfg.CRORE
    g["avg_ticket"] = g["txn_amount"] / g["txn_count"].replace(0, np.nan)
    g["share_pct"] = 100 * g["txn_amount"] / g["txn_amount"].sum()
    return g


def state_growth_table(b: DataBundle, sel: Selection) -> pd.DataFrame:
    """Per-state value growth: YoY (selected year vs previous) and CAGR 2018->2022."""
    f = in_regions(flows_with_type(b, sel.trans_type), sel.regions)
    ann = f.groupby(["state", "region", "year"], as_index=False)["txn_amount"].sum()
    pv = ann.pivot(index=["state", "region"], columns="year", values="txn_amount")
    out = pd.DataFrame(index=pv.index)
    out["value_2018_cr"] = pv[2018] / cfg.CRORE
    out["value_2022_cr"] = pv[2022] / cfg.CRORE
    out["cagr"] = [metrics.cagr(a, c, 4) for a, c in zip(pv[2018], pv[2022])]
    yr = sel.year or 2022
    if yr - 1 in pv.columns:
        out["yoy"] = pv[yr] / pv[yr - 1] - 1
    else:
        out["yoy"] = np.nan
    return out.reset_index()


def brand_frame(b: DataBundle, sel: Selection) -> pd.DataFrame:
    """Brand shares of users.  Brand data ends 2022 Q1, so later periods clamp."""
    y = sel.year if (sel.year is not None and sel.year <= 2021) else (sel.year or 2022)
    d = b.bb
    d = d[d["year"] == y] if y else d
    if d.empty:
        d = b.bb[b.bb["period_id"] == b.bb["period_id"].max()]
    last = d["period_id"].max()
    d = d[d["period_id"] == last]
    d = in_regions(d, sel.regions)
    g = d.groupby("brand", as_index=False)["user_count"].sum()
    g["share_pct"] = 100 * g["user_count"] / g["user_count"].sum()
    return g.sort_values("user_count", ascending=False)
