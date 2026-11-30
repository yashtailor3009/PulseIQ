"""
Offline smoke test.

Streamlit and Plotly are replaced by recording stubs so that ALL of our own
Python (pandas filtering, KPI maths, chart-data preparation, SQL playground
logic) executes for every page under many filter combinations.

What it proves : no KeyError / TypeError / empty-frame crashes in our code.
What it cannot: that Plotly/Streamlit accept our arguments (needs the real libs -
                run `streamlit run app.py` for that).
Usage: python tests/smoke_with_stubs.py
"""
from __future__ import annotations

import contextlib
import importlib
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CHOICES: dict[str, object] = {}
CALLS: list[str] = []


class _Ctx(MagicMock):
    def __enter__(self): return self
    def __exit__(self, *a): return False


class SessionState(dict):
    def __getattr__(self, k): return self.get(k)
    def __setattr__(self, k, v): self[k] = v


def build_streamlit_stub():
    st = types.ModuleType("streamlit")
    st.session_state = SessionState()

    def cache_data(*a, **k):
        if a and callable(a[0]):
            return a[0]
        return lambda f: f
    st.cache_data = cache_data
    st.cache_resource = cache_data

    def _pick(label, options, index=0, **k):
        for key, val in CHOICES.items():
            if str(label).startswith(key):
                return val
        opts = list(options)
        v = opts[index] if opts else None
        if k.get("key"):
            st.session_state.setdefault(k["key"], v)
            return st.session_state[k["key"]]
        return v
    st.selectbox = lambda label, options, index=0, **k: _pick(label, options, index, **k)
    st.radio = lambda label, options, index=0, **k: _pick(label, options, index, **k)
    st.multiselect = lambda label, options, default=None, **k: CHOICES.get(label[:2], default or [])

    def columns(spec, **k):
        n = spec if isinstance(spec, int) else len(spec)
        cols = [_Ctx() for _ in range(n)]
        for c in cols:                       # widgets called as column.method(...)
            c.selectbox = st.selectbox
            c.markdown = lambda *a, **kw: None
        return cols
    st.columns = columns
    st.tabs = lambda labels: [_Ctx() for _ in labels]
    st.expander = lambda *a, **k: _Ctx()
    st.sidebar = _Ctx()
    for name in ("selectbox", "radio", "multiselect", "expander"):
        setattr(st.sidebar, name, getattr(st, name))
    st.sidebar.markdown = lambda *a, **k: None
    st.sidebar.caption = lambda *a, **k: None
    st.sidebar.radio = lambda label, options, **k: CHOICES.get("PAGE", list(options)[0])

    def text_area(label, key=None, **k):
        return st.session_state.get(key, "")
    st.text_area = text_area
    st.button = lambda *a, **k: CHOICES.get("BTN", False)
    st.checkbox = lambda *a, **k: False
    st.download_button = lambda *a, **k: False
    st.slider = lambda *a, **k: 10
    for name in ("markdown", "caption", "write", "code", "dataframe", "plotly_chart", "set_page_config", "error",
                 "warning", "info", "exception", "title", "header", "subheader", "success"):
        setattr(st, name, lambda *a, _n=name, **k: CALLS.append(_n))
    return st


def build_plotly_stubs():
    plotly = MagicMock()
    go = MagicMock()
    subplots = MagicMock()
    sys.modules.update({"plotly": plotly, "plotly.graph_objects": go, "plotly.subplots": subplots})
    plotly.graph_objects = go
    plotly.subplots = subplots


def main() -> int:
    sys.modules["streamlit"] = build_streamlit_stub()
    build_plotly_stubs()
    from pulseiq import data, analysis, db
    from pulseiq.data import Selection
    import pulseiq.components  # noqa: F401  (imports streamlit stub)
    F = analysis.build_facts()
    pages = ["overview", "geo", "trends", "types", "users", "top", "compare", "insights_page", "sql_playground", "guide"]
    mods = {p: importlib.import_module(f"views.{p}") for p in pages}

    scenarios = {
        "default 2022": Selection(),
        "all years": Selection(year=None),
        "2021 Q3 state": Selection(year=2021, quarter=3, state="Karnataka"),
        "QoQ annual": Selection(year=2022, quarter=1, growth_basis="QoQ", granularity="Annual"),
        "merchant type": Selection(trans_type="Merchant payments", metric="Avg Ticket Size"),
        "regions + users": Selection(regions=["South", "North-East"], metric="Registered Users", top_n=5),
        "ladakh 2018": Selection(year=2018, quarter=1, state="Ladakh", metric="Txns per User (per qtr)"),
        "adjusted": Selection(adjusted=True),
        "adjusted type": Selection(adjusted=True, trans_type="Others", brand="Vivo"),
        "tiny UT": Selection(state="Lakshadweep", year=2022, quarter=4, adjusted=True),
    }
    failures = 0
    for sname, sel in scenarios.items():
        b = data.load_bundle(sel.adjusted)
        for p, m in mods.items():
            try:
                m.render(sel, b, F)
            except Exception as exc:  # noqa: BLE001
                import traceback
                failures += 1
                print(f"✗ [{sname}] {p}: {type(exc).__name__}: {exc}")
                traceback.print_exc(limit=3)
    # sidebar + full app routing under default state
    import pulseiq.sidebar as sbm
    page, sel = sbm.render_sidebar()
    print("sidebar ->", page, sel.period_label, "adjusted" if sel.adjusted else "raw")
    # SQL playground: run with button pressed on a library query
    CHOICES["BTN"] = True
    lib = db.load_query_library()
    sys.modules["streamlit"].session_state["sql_text"] = lib[5].sql
    try:
        mods["sql_playground"].render(Selection(), data.load_bundle(False), F)
    except Exception as exc:  # noqa: BLE001
        failures += 1
        print("✗ playground run:", exc)
    print("\nSMOKE TEST:", "PASSED" if failures == 0 else f"{failures} FAILURES", f"({len(scenarios)} scenarios x {len(pages)} pages)")
    return failures


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
