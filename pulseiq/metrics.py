"""
pulseiq.metrics
===============
Pure, side-effect-free analytics helpers (pandas / numpy only).

Everything here is unit-tested in ``tests/test_metrics.py`` and has no
dependency on Streamlit or Plotly, so the same maths feeds the dashboard,
the PDF report and the slide deck.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from pulseiq import config as cfg


# --------------------------------------------------------------------------
# Growth maths
# --------------------------------------------------------------------------
def cagr(start: float, end: float, years: float) -> float | None:
    """Compound annual growth rate as a fraction (0.5 == 50 %).  None if undefined."""
    if start is None or end is None or years <= 0 or start <= 0 or end <= 0:
        return None
    return (end / start) ** (1.0 / years) - 1.0


def pct_change(new: float, old: float) -> float | None:
    """Percentage change as a fraction; None when the base is zero/missing."""
    if old is None or new is None or old == 0 or (isinstance(old, float) and math.isnan(old)):
        return None
    return new / old - 1.0


def add_growth(df: pd.DataFrame, col: str, group: str | list[str] | None = None,
               order: str = "period_id") -> pd.DataFrame:
    """Append ``<col>_qoq`` and ``<col>_yoy`` (fractions) to a quarterly frame."""
    df = df.sort_values(([group] if isinstance(group, str) else group or []) + [order]).copy()
    g = df.groupby(group, sort=False)[col] if group else df[col]
    df[f"{col}_qoq"] = g.pct_change(1)
    df[f"{col}_yoy"] = g.pct_change(4)
    return df


def hhi(shares_pct: pd.Series) -> float:
    """Herfindahl-Hirschman index on shares expressed in percent (0-10,000)."""
    return float((shares_pct ** 2).sum())


def pareto_table(df: pd.DataFrame, label: str, value: str) -> pd.DataFrame:
    """Sorted table with share, cumulative share and ABC class (A<=80 %, B<=95 %)."""
    t = df[[label, value]].sort_values(value, ascending=False).reset_index(drop=True)
    t["share_pct"] = 100 * t[value] / t[value].sum()
    t["cum_share_pct"] = t["share_pct"].cumsum()
    prior = t["cum_share_pct"] - t["share_pct"]
    t["abc"] = np.where(prior < 80, "A", np.where(prior < 95, "B", "C"))
    return t


# --------------------------------------------------------------------------
# Indian-style number formatting
# --------------------------------------------------------------------------
def fmt_inr(amount_inr: float | None, short: bool = True) -> str:
    """Rupee amount -> '₹64.27 L Cr' / '₹1,205 Cr' / '₹12.3 Lakh'."""
    if amount_inr is None or (isinstance(amount_inr, float) and math.isnan(amount_inr)):
        return "-"
    cr = amount_inr / cfg.CRORE
    if cr >= 1e5:
        return f"₹{cr / 1e5:,.2f} L Cr"        # lakh crore
    if cr >= 1:
        return f"₹{cr:,.0f} Cr"
    return f"₹{amount_inr / 1e5:,.2f} Lakh"


def fmt_count(n: float | None) -> str:
    """Plain count -> '3.93 B' style but with Indian units for readability."""
    if n is None or (isinstance(n, float) and math.isnan(n)):
        return "-"
    a = abs(n)
    if a >= 1e9:
        return f"{n / 1e9:,.2f} B"
    if a >= 1e7:
        return f"{n / 1e7:,.2f} Cr"
    if a >= 1e5:
        return f"{n / 1e5:,.2f} L"
    if a >= 1e3:
        return f"{n / 1e3:,.1f} K"
    return f"{n:,.0f}"


def fmt_pct(x: float | None, digits: int = 1, signed: bool = True) -> str:
    """Fraction -> '+12.3%'."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x * 100:+.{digits}f}%" if signed else f"{x * 100:.{digits}f}%"


def pretty_state(s: str) -> str:
    """Shorten the very long UT name for chart labels."""
    return "DNH & DD" if s.startswith("Dadra") else ("A&N Islands" if s.startswith("Andaman") else s)
