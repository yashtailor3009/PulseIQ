"""Unit tests for pure maths helpers."""
import math
import pandas as pd
from pulseiq import metrics


def test_cagr_known_value():
    assert abs(metrics.cagr(100, 1600, 4) - 1.0) < 1e-9          # 16x in 4 years = 100% p.a.


def test_cagr_guards():
    assert metrics.cagr(0, 10, 4) is None and metrics.cagr(10, 20, 0) is None


def test_pct_change():
    assert metrics.pct_change(150, 100) == 0.5
    assert metrics.pct_change(1, 0) is None


def test_hhi_bounds():
    assert metrics.hhi(pd.Series([100.0])) == 10_000
    assert abs(metrics.hhi(pd.Series([50.0, 50.0])) - 5_000) < 1e-9


def test_pareto_classes():
    df = pd.DataFrame({"s": list("abcde"), "v": [80, 10, 5, 3, 2]})
    t = metrics.pareto_table(df, "s", "v")
    assert t.loc[0, "abc"] == "A" and t["abc"].iloc[-1] == "C"
    assert abs(t["cum_share_pct"].iloc[-1] - 100) < 1e-9


def test_formatters():
    assert metrics.fmt_inr(6.4266e13).startswith("₹64.27 L Cr")
    assert metrics.fmt_inr(1.205e10) == "₹1,205 Cr"
    assert metrics.fmt_count(1.2e7) == "1.20 Cr" and metrics.fmt_count(3.93e10) == "39.30 B"
    assert metrics.fmt_pct(0.123) == "+12.3%" and metrics.fmt_pct(None) == "-"


def test_add_growth_lags():
    df = pd.DataFrame({"period_id": range(1, 9), "x": [1, 2, 4, 8, 16, 32, 64, 128.0]})
    g = metrics.add_growth(df, "x")
    assert g["x_qoq"].iloc[1] == 1.0 and g["x_yoy"].iloc[4] == 15.0
