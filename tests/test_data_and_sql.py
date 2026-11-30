"""Integration tests: ETL output, SQL views, query library, playground guard-rails, selection logic."""
import pytest
from pulseiq import analysis, data, db
from pulseiq.data import Selection


@pytest.fixture(scope="module")
def con():
    c = db.get_connection()
    yield c
    c.close()


def test_row_counts(con):
    n = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # noqa: E731
    assert n("dim_state") == 36 and n("dim_period") == 20
    assert n("fact_agg_transaction") == 3594 and n("fact_map_transaction") == 14636


def test_totals_reconcile(con):
    a = con.execute("SELECT SUM(txn_count) FROM fact_agg_transaction").fetchone()[0]
    m = con.execute("SELECT SUM(txn_count) FROM fact_map_transaction").fetchone()[0]
    assert a == m


def test_users_are_cumulative(con):
    bad = db.run_user_query(con, [q for q in db.load_query_library() if q.qid == "Q04"][0].sql)
    assert len(bad.df) == 0


def test_national_headlines(con):
    y = db.read_sql(con, "SELECT * FROM v_national_year").set_index("year")
    assert y.loc[2022, "txn_count"] == 39_301_293_734
    assert round(y.loc[2022, "txn_amount_cr"]) == 6_426_633


def test_every_library_query_runs():
    c = db.get_connection()
    lib = db.load_query_library()
    assert len(lib) == 38 and len({q.qid for q in lib}) == 38
    for q in lib:
        r = db.run_user_query(c, q.sql)
        assert r.error is None, f"{q.qid}: {r.error}"
        assert q.insight and q.title
    c.close()


@pytest.mark.parametrize("bad_sql", ["DROP TABLE dim_state", "SELECT 1; SELECT 2", "UPDATE dim_state SET state='x'",
                                     "WITH x AS (SELECT 1) DELETE FROM dim_state", "PRAGMA table_info(dim_state)", ""])
def test_playground_blocks_unsafe(con, bad_sql):
    assert db.run_user_query(con, bad_sql).error


def test_playground_allows_select_and_literals(con):
    r = db.run_user_query(con, "SELECT 'drop table' AS txt, 1 AS n -- trailing comment")
    assert r.error is None and r.df.iloc[0, 1] == 1


def test_readonly_connection_cannot_write(con):
    with pytest.raises(Exception):
        con.execute("DELETE FROM dim_state")


def test_adjusted_view_removes_flagged():
    raw = data.load_bundle(False).sq.query("year == 2022").txn_amount.sum()
    adj = data.load_bundle(True).sq.query("year == 2022").txn_amount.sum()
    assert adj < raw and abs(raw - adj - 5.3916e12) < 5e10


def test_selection_logic():
    b = data.load_bundle(False)
    k = data.kpis(b, Selection(year=2022, quarter=None))
    assert abs(k["delta"]["txn_amount"] - 0.857) < 0.01 and k["prior"] == (2021, None)
    assert data.kpis(b, Selection(year=None))["prior"] is None
    sf = data.state_frame(b, Selection(year=2022, quarter=4, trans_type="Merchant payments"))
    assert sf.txn_amount_cr.sum() > 0 and len(sf) == 36


def test_facts_are_consistent_with_sql(con):
    F = analysis.build_facts()
    assert abs(F["national"]["cagr_value"] - 1.5085) < 1e-3
    assert F["integrity"]["telangana_rank_raw"] == 1 and F["integrity"]["telangana_rank_adj"] == 5
    assert abs(F["covid"]["qoq"] + 0.1075) < 1e-3
