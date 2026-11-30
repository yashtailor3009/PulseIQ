"""SQL Playground - a safe, read-only live SQL console on the PhonePe star schema."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pulseiq import charts, components as ui, db
from pulseiq import config as cfg

CHALLENGES = [
    ("Easy", "Which 5 states had the highest transaction value in 2022?", "SELECT state, txn_amount_cr FROM v_state_year WHERE year = 2022 ORDER BY txn_amount DESC LIMIT 5;"),
    ("Easy", "How many registered users did Gujarat have at the end of 2022?", "SELECT state, registered_users FROM v_state_quarter WHERE state = 'Gujarat' AND period_id = 20224;"),
    ("Medium", "Average ticket size by payment type in 2022 (₹ per transaction)", "SELECT trans_type, ROUND(SUM(txn_amount)/SUM(txn_count),0) AS avg_ticket FROM v_trans_type_quarter WHERE year = 2022 GROUP BY trans_type;"),
    ("Medium", "Each region's share of 2022 transaction value", "SELECT region, ROUND(100.0*SUM(txn_amount)/(SELECT SUM(txn_amount) FROM v_state_year WHERE year=2022),1) AS share_pct FROM v_state_year WHERE year=2022 GROUP BY region ORDER BY share_pct DESC;"),
    ("Hard", "For each state, the quarter with the highest QoQ value growth after 2018", "WITH g AS (SELECT state, period_label, 100.0*(txn_amount/LAG(txn_amount) OVER (PARTITION BY state ORDER BY period_id)-1) AS qoq FROM v_state_quarter) SELECT state, period_label, ROUND(qoq,1) AS qoq_pct FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY state ORDER BY qoq DESC) rn FROM g WHERE qoq IS NOT NULL AND period_label NOT LIKE '2018%') WHERE rn=1 ORDER BY qoq_pct DESC LIMIT 10;"),
]


@st.cache_data(show_spinner=False)
def _schema() -> pd.DataFrame:
    con = db.get_connection()
    try:
        objs = pd.read_sql_query("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name", con)
        rows = []
        for n, t in zip(objs["name"], objs["type"]):
            for r in con.execute(f"PRAGMA table_info('{n}')").fetchall():
                rows.append(dict(object=n, kind=t, column=r[1], dtype=r[2]))
        return pd.DataFrame(rows)
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def _library():
    return db.load_query_library()


def _load_choice():
    lib = {q.label: q for q in _library_labeled()}
    st.session_state["sql_text"] = lib[st.session_state["lib_choice"]].sql


def _library_labeled():
    out = []
    for q in _library():
        q.label = f"{q.qid} · {q.title}"          # attach a display label
        out.append(q)
    return out


def render(sel, b, F):
    ui.hero("SQL Playground", "Write SQL against the live PulseIQ database. Read-only: SELECT / WITH only, 5,000-row cap, 8-second timeout.",
            [("SQLite", ""), ("38 ready-made queries", "ok"), ("read-only", "ok")])
    lib = _library_labeled()
    if "sql_text" not in st.session_state:
        st.session_state["sql_text"] = lib[4].sql
    if "history" not in st.session_state:
        st.session_state["history"] = []

    left, right = st.columns([1, 2.4])
    with left:
        ui.section("Query library", "all queries live in sql/02_analysis_queries.sql")
        cats = sorted({q.category for q in lib})
        cat = st.selectbox("Category", ["All"] + cats)
        choices = [q.label for q in lib if cat == "All" or q.category == cat]
        st.selectbox("Load a query", choices, key="lib_choice", on_change=_load_choice)
        with st.expander("📚 Schema browser"):
            sc = _schema()
            obj = st.selectbox("Table / view", sc["object"].unique().tolist(), index=sc["object"].unique().tolist().index("v_state_quarter"))
            ui.show_table(sc[sc["object"] == obj][["column", "dtype"]])
        with st.expander("🎯 Practice challenges"):
            for i, (lvl, q, solution) in enumerate(CHALLENGES):
                st.markdown(f"**{lvl}** - {q}")
                if st.checkbox("Show a solution", key=f"sol_{i}"):
                    st.code(solution, language="sql")
        with st.expander("🕘 History"):
            for h in st.session_state["history"][-6:][::-1]:
                st.code(h[:300], language="sql")
    with right:
        sql = st.text_area("SQL editor", key="sql_text", height=300, label_visibility="collapsed")
        c1, c2, c3 = st.columns([1, 1, 3])
        run = c1.button("▶ Run query")
        explain = c2.checkbox("Explain plan")
        sel_q = next((q for q in lib if q.label == st.session_state.get("lib_choice")), None)
        if sel_q and sel_q.sql.strip() == sql.strip():
            ui.callout(f"<b>{sel_q.title}</b> - {sel_q.description}")
        if run or st.session_state.get("autorun_once") is None:
            st.session_state["autorun_once"] = True
            con = db.get_connection()
            try:
                res = db.run_user_query(con, sql)
                if explain and not res.error:
                    plan = pd.read_sql_query("EXPLAIN QUERY PLAN " + db._strip_comments(sql).strip().rstrip(";"), con)
                    st.session_state["plan"] = plan
                else:
                    st.session_state["plan"] = None
            finally:
                con.close()
            st.session_state["result"] = res
            if run:
                st.session_state["history"].append(sql)
        res = st.session_state.get("result")
        if res is None:
            return
        if res.error:
            st.error(res.error)
            return
        df = res.df
        st.caption(f"{len(df):,} rows · {res.elapsed_ms:,.0f} ms" + (" · result truncated at 5,000 rows" if res.truncated else ""))
        ui.show_table(df, height=340)
        if sel_q and sel_q.insight and sel_q.sql.strip() == sql.strip():
            ui.callout(f"💡 <b>Insight:</b> {sel_q.insight}")
        if st.session_state.get("plan") is not None:
            with st.expander("Query plan"):
                ui.show_table(st.session_state["plan"])
        a, bcol = st.columns([1, 4])
        a.download_button("⬇ CSV", df.to_csv(index=False).encode("utf-8"), "pulseiq_query.csv", "text/csv")
        num = df.select_dtypes("number").columns.tolist()
        if len(df.columns) >= 2 and num and len(df) <= 400:
            with st.expander("📊 Quick chart", expanded=True):
                k1, k2, k3 = st.columns(3)
                xcol = k1.selectbox("X axis", df.columns.tolist(), index=0)
                ycols = k2.multiselect("Y axis", num, default=[c for c in num if c != xcol][:1])
                kind = k3.selectbox("Type", ["Bar", "Line"])
                if ycols:
                    fig = go.Figure()
                    for yc in ycols:
                        (fig.add_trace(go.Bar(x=df[xcol].astype(str), y=df[yc], name=yc)) if kind == "Bar"
                         else fig.add_trace(go.Scatter(x=df[xcol].astype(str), y=df[yc], name=yc, mode="lines+markers")))
                    ui.show_plot(charts._finish(fig, "Query result", 380), key="sql_chart")
