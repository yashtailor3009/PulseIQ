"""
etl.preprocess
==============
Data-preprocessing pipeline for the PhonePe Pulse extracts.

    raw CSV  ->  clean / standardise  ->  SQLite star schema  ->  Power BI CSVs

Run it directly::

    python -m etl.preprocess

Cleaning decisions (each is logged in ``data/processed/data_quality_report.md``):
  1. Drop the stray ``Unnamed: 0`` pandas index column present in every file.
  2. Convert URL-style state slugs ('andaman-&-nicobar-islands') to proper
     names ('Andaman & Nicobar Islands').
  3. Strip the trailing ' district' from district names so the *map_* and
     *top_* files join cleanly, then title-case them.
  4. Replace free-text year/quarter by a ``period_id`` surrogate key.
  5. Validate: no nulls, no duplicate grain, aggregated == map totals.
"""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pandas as pd

from pulseiq import config as cfg

log = logging.getLogger("pulseiq.etl")

RAW_FILES = {
    "agg_txn": "aggregated_transaction.csv",
    "agg_user": "aggregated_user.csv",
    "map_txn": "map_transaction.csv",
    "map_user": "map_user.csv",
    "top_txn": "top_transaction.csv",
    "top_user": "top_user.csv",
}


# Districts excluded in the "adjusted" view.  Rule: a district whose quarterly
# transaction count rose >= 1.8x in ONE quarter while its registered users grew
# < 25%, adding > Rs 20,000 crore of value.  Both breaches are in 2022 Q3.
FLAGGED_DISTRICTS = [
    ("Telangana", "Hyderabad",
     "2022 Q3: txns x2.28 and value +Rs 81,000 cr in one quarter while users grew only 5%"),
    ("Madhya Pradesh", "Chhindwara",
     "2022 Q3: txns x18.9 (9M -> 169M) while users grew only 5%"),
]


# --------------------------------------------------------------------------
# 1. Cleaning helpers
# --------------------------------------------------------------------------
def clean_state_name(slug: str) -> str:
    """'dadra-&-nagar-haveli-&-daman-&-diu' -> 'Dadra & Nagar Haveli & Daman & Diu'."""
    return slug.replace("-", " ").title().replace(" & ", " & ")


def clean_district_name(name: str) -> str:
    """'ahmadabad district' -> 'Ahmadabad'  (also collapses repeated spaces)."""
    name = name.strip().lower()
    if name.endswith(" district"):
        name = name[: -len(" district")]
    return " ".join(name.split()).title()


def load_raw(raw_dir: Path = cfg.RAW_DIR) -> dict[str, pd.DataFrame]:
    """Read the six raw CSVs, drop the index column and standardise names."""
    frames: dict[str, pd.DataFrame] = {}
    for key, fname in RAW_FILES.items():
        df = pd.read_csv(raw_dir / fname)
        df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
        df["state"] = df["states"].map(clean_state_name)
        df = df.drop(columns="states")
        if "district" in df.columns:
            df["district"] = df["district"].map(clean_district_name)
        df["period_id"] = df["year"] * 10 + df["quarter"]
        frames[key] = df
        log.info("loaded %-9s rows=%6d", key, len(df))
    return frames


# --------------------------------------------------------------------------
# 2. Dimensions
# --------------------------------------------------------------------------
def build_dim_state(states: list[str]) -> pd.DataFrame:
    rows = []
    for i, st in enumerate(sorted(states), start=1):
        lat, lon = cfg.STATE_CENTROIDS[st]
        rows.append(
            dict(state_id=i, state=st, region=cfg.REGION_BY_STATE[st],
                 is_ut=int(st in cfg.UNION_TERRITORIES), latitude=lat, longitude=lon)
        )
    return pd.DataFrame(rows)


def build_dim_period() -> pd.DataFrame:
    rows, idx = [], 0
    for y in cfg.YEARS:
        for q in cfg.QUARTERS:
            idx += 1
            end = pd.Timestamp(year=y, month=q * 3, day=1) + pd.offsets.MonthEnd(0)
            rows.append(dict(period_id=y * 10 + q, year=y, quarter=q,
                             period_label=f"{y} Q{q}",
                             quarter_end_date=end.strftime("%Y-%m-%d"),
                             period_index=idx))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 3. Validation
# --------------------------------------------------------------------------
def validate(frames: dict[str, pd.DataFrame]) -> list[dict]:
    """Return a list of {check, status, detail} dicts (also used in the report)."""
    out: list[dict] = []

    def add(check: str, ok: bool, detail: str):
        out.append(dict(check=check, status="PASS" if ok else "FAIL", detail=detail))

    for k, df in frames.items():
        add(f"{k}: no null values", int(df.isna().sum().sum()) == 0,
            f"{int(df.isna().sum().sum())} nulls in {len(df):,} rows")

    grain = {
        "agg_txn": ["state", "period_id", "trans_type"],
        "agg_user": ["state", "period_id", "brand"],
        "map_txn": ["state", "period_id", "district"],
        "map_user": ["state", "period_id", "district"],
        "top_txn": ["state", "period_id", "district"],
        "top_user": ["state", "period_id", "district"],
    }
    for k, cols in grain.items():
        d = int(frames[k].duplicated(cols).sum())
        add(f"{k}: unique grain {cols}", d == 0, f"{d} duplicate keys")

    # aggregated transactions must equal the sum of district-level rows
    a = frames["agg_txn"].groupby(["state", "period_id"])[["trans_counts", "amount"]].sum()
    m = frames["map_txn"].groupby(["state", "period_id"])[["trans_counts", "amount"]].sum()
    j = a.join(m, lsuffix="_a", rsuffix="_m", how="outer")
    cnt_bad = int((j.trans_counts_a != j.trans_counts_m).sum())
    amt_bad = int(((j.amount_a - j.amount_m).abs() > 1.0).sum())  # tolerate Rs 1 rounding
    add("agg_txn == map_txn (counts)", cnt_bad == 0, f"{cnt_bad} state-quarters differ")
    add("agg_txn == map_txn (amount, tol. Rs 1)", amt_bad == 0, f"{amt_bad} state-quarters differ")

    # registered users: brand split must equal district sum
    au = frames["agg_user"].groupby(["state", "period_id"]).user_counts.sum()
    mu = frames["map_user"].groupby(["state", "period_id"]).registered_user_counts.sum()
    k = pd.concat([au, mu], axis=1, keys=["a", "m"]).dropna()
    bad = int((k.a != k.m).sum())
    add("agg_user == map_user (registered users)", bad == 0,
        f"{bad} of {len(k)} overlapping state-quarters differ")

    # coverage
    exp = 36 * 20
    n = frames["agg_txn"][["state", "period_id"]].drop_duplicates().shape[0]
    add("transaction coverage 36 states x 20 quarters", n == exp, f"{n} of {exp} state-quarters present")
    periods = sorted(frames["agg_user"].period_id.unique())
    add("aggregated_user coverage", periods[-1] == 20221,
        f"brand-level user data ends at {periods[-1] // 10} Q{periods[-1] % 10} "
        "(registered users for later quarters come from map_user)")

    # districts present in users but not in transactions (informational)
    mt_keys = set(map(tuple, frames["map_txn"][["state", "period_id", "district"]].values))
    mu_keys = set(map(tuple, frames["map_user"][["state", "period_id", "district"]].values))
    only_u = len(mu_keys - mt_keys)
    add("district keys: users without transactions (info)", True,
        f"{only_u} district-quarters have users but no transactions (kept, LEFT JOIN)")
    return out


# --------------------------------------------------------------------------
# 4. Build the database
# --------------------------------------------------------------------------
def build_database(db_path: Path = cfg.DB_PATH, raw_dir: Path = cfg.RAW_DIR,
                   write_reports: bool = True, export_powerbi: bool = True) -> Path:
    """Create the SQLite database from scratch and return its path."""
    frames = load_raw(raw_dir)
    checks = validate(frames)
    failed = [c for c in checks if c["status"] == "FAIL"]
    if failed:
        raise ValueError(f"Data validation failed: {failed}")

    dim_state = build_dim_state(sorted(frames["agg_txn"].state.unique()))
    dim_period = build_dim_period()
    sid = dict(zip(dim_state.state, dim_state.state_id))

    def to_fact(df: pd.DataFrame, rename: dict[str, str], cols: list[str]) -> pd.DataFrame:
        df = df.copy()
        df["state_id"] = df["state"].map(sid)
        return df.rename(columns=rename)[cols]

    facts = {
        "fact_agg_transaction": to_fact(
            frames["agg_txn"], {"trans_counts": "txn_count", "amount": "txn_amount"},
            ["state_id", "period_id", "trans_type", "txn_count", "txn_amount"]),
        "fact_agg_user": to_fact(
            frames["agg_user"], {"user_counts": "user_count", "percentage": "brand_share"},
            ["state_id", "period_id", "brand", "user_count", "brand_share"]),
        "fact_map_transaction": to_fact(
            frames["map_txn"], {"trans_counts": "txn_count", "amount": "txn_amount"},
            ["state_id", "period_id", "district", "txn_count", "txn_amount"]),
        "fact_map_user": to_fact(
            frames["map_user"], {"registered_user_counts": "registered_users"},
            ["state_id", "period_id", "district", "registered_users"]),
        "fact_top_transaction": to_fact(
            frames["top_txn"], {"trans_counts": "txn_count", "amount": "txn_amount"},
            ["state_id", "period_id", "district", "txn_count", "txn_amount"]),
        "fact_top_user": to_fact(
            frames["top_user"], {"registered_user_counts": "registered_users"},
            ["state_id", "period_id", "district", "registered_users"]),
    }

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    try:
        # Create tables/indexes/views from the SQL deliverable itself, so the
        # database always matches the SQL file the project ships with.
        con.executescript(cfg.SCHEMA_SQL.read_text(encoding="utf-8"))
        dim_state.to_sql("dim_state", con, if_exists="append", index=False)
        dim_period.to_sql("dim_period", con, if_exists="append", index=False)
        for name, df in facts.items():
            df.to_sql(name, con, if_exists="append", index=False, chunksize=5000)
            log.info("wrote %-22s rows=%6d", name, len(df))
        # Data-integrity register (rule + evidence: sql/02 queries Q36-Q38)
        con.executemany(
            "INSERT INTO dq_flagged_district(state_id, district, reason) VALUES (?, ?, ?)",
            [(sid[st], dist, why) for st, dist, why in FLAGGED_DISTRICTS],
        )
        con.commit()
        con.execute("ANALYZE")
    finally:
        con.close()

    if write_reports:
        write_quality_report(checks, db_path)
    if export_powerbi:
        export_powerbi_csvs(db_path)
    log.info("database ready: %s", db_path)
    return db_path


def write_quality_report(checks: list[dict], db_path: Path) -> Path:
    path = cfg.PROCESSED_DIR / "data_quality_report.md"
    lines = ["# PulseIQ - Data Quality Report", "",
             "| # | Check | Status | Detail |", "|---|-------|--------|--------|"]
    for i, c in enumerate(checks, 1):
        lines.append(f"| {i} | {c['check']} | **{c['status']}** | {c['detail']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# 5. Power BI exports (tidy CSVs straight from the SQL views)
# --------------------------------------------------------------------------
def export_powerbi_csvs(db_path: Path = cfg.DB_PATH, out_dir: Path = cfg.POWERBI_DATA_DIR) -> None:
    """Dump the model tables Power BI imports (see powerbi/POWERBI_GUIDE.md)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    queries = {
        "dim_state": "SELECT state_id, state, 'India' AS country, region, is_ut, latitude, longitude FROM dim_state",
        "dim_period": "SELECT * FROM dim_period",
        "fact_state_quarter":
            "SELECT state, period_id, txn_count, txn_amount, registered_users FROM v_state_quarter",
        "fact_trans_type":
            "SELECT state, period_id, trans_type, txn_count, txn_amount FROM v_trans_type_quarter",
        "fact_brand": "SELECT state, period_id, brand, user_count, brand_share FROM v_brand_quarter",
        "fact_district":
            "SELECT v.state, v.district, v.period_id, v.txn_count, v.txn_amount, v.registered_users, "
            "CASE WHEN EXISTS (SELECT 1 FROM dq_flagged_district f JOIN dim_state s ON s.state_id = f.state_id "
            "WHERE s.state = v.state AND f.district = v.district) THEN 1 ELSE 0 END AS is_flagged "
            "FROM v_district_quarter v",
        "fact_top_districts":
            "SELECT state, district, period_id, txn_count, txn_amount, registered_users FROM v_top_districts",
    }
    con = sqlite3.connect(db_path)
    try:
        for name, q in queries.items():
            pd.read_sql_query(q, con).to_csv(out_dir / f"{name}.csv", index=False)
    finally:
        con.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    build_database()
