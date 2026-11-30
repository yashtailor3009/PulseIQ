"""
pulseiq.db
==========
Database access layer.

* ``get_connection``  - read-only SQLite connection (dashboard + playground).
* ``read_sql``        - run a parameterised query and return a DataFrame.
* ``run_user_query``  - guarded executor for the *SQL Playground*: only a
                        single SELECT / WITH statement, row-limited and
                        time-limited, against a read-only connection.
* ``load_query_library`` - parses ``sql/02_analysis_queries.sql`` into named
                        queries so the SQL file is the single source of truth
                        for both the report and the playground.
"""
from __future__ import annotations

import math
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from pulseiq import config as cfg

MAX_PLAYGROUND_ROWS = 5_000
PLAYGROUND_TIMEOUT_S = 8.0


# --------------------------------------------------------------------------
# Connections
# --------------------------------------------------------------------------
def _register_math(con: sqlite3.Connection) -> None:
    """Some Python builds ship SQLite without math functions; add them so the
    SQL (CAGR needs POW, trend needs LN/EXP) is portable."""
    con.create_function("POW", 2, lambda a, b: None if a is None or b is None else math.pow(a, b), deterministic=True)
    con.create_function("LN", 1, lambda a: None if a is None or a <= 0 else math.log(a), deterministic=True)
    con.create_function("EXP", 1, lambda a: None if a is None else math.exp(a), deterministic=True)
    con.create_function("SQRT", 1, lambda a: None if a is None or a < 0 else math.sqrt(a), deterministic=True)


def ensure_database(db_path: Path = cfg.DB_PATH) -> Path:
    """Build the database on first run (keeps `streamlit run app.py` one step)."""
    if not db_path.exists():
        from etl.preprocess import build_database  # local import: ETL is optional at runtime
        build_database(db_path)
    return db_path


def get_connection(db_path: Path = cfg.DB_PATH, read_only: bool = True) -> sqlite3.Connection:
    """Open a connection.  ``read_only=True`` uses SQLite's URI ``mode=ro`` so
    even a crafted query cannot modify data."""
    ensure_database(db_path)
    uri = f"file:{db_path.as_posix()}?mode={'ro' if read_only else 'rwc'}"
    con = sqlite3.connect(uri, uri=True, check_same_thread=False)
    _register_math(con)
    return con


def read_sql(con: sqlite3.Connection, sql: str, params: tuple | dict | None = None) -> pd.DataFrame:
    """Thin wrapper around pandas.read_sql_query."""
    return pd.read_sql_query(sql, con, params=params)


# --------------------------------------------------------------------------
# SQL playground guard-rails
# --------------------------------------------------------------------------
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex|truncate)\b",
    re.IGNORECASE,
)


@dataclass
class QueryResult:
    df: pd.DataFrame | None
    elapsed_ms: float
    truncated: bool
    error: str | None = None


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def validate_user_sql(sql: str) -> str | None:
    """Return an error message if the SQL is not allowed, else None."""
    body = _strip_comments(sql).strip().rstrip(";").strip()
    if not body:
        return "Please type a query first."
    if ";" in body:
        return "Only one statement at a time, please (remove the extra ';')."
    if not re.match(r"^(select|with)\b", body, re.IGNORECASE):
        return "Only SELECT queries (optionally starting with WITH) are allowed in the playground."
    # strip string literals before scanning for forbidden keywords
    scrubbed = re.sub(r"'(?:[^']|'')*'", "''", body)
    hit = _FORBIDDEN.search(scrubbed)
    if hit:
        return f"The keyword '{hit.group(0).upper()}' is not allowed - the playground is read-only."
    return None


def run_user_query(con: sqlite3.Connection, sql: str) -> QueryResult:
    """Execute a user supplied SELECT safely (row cap + wall-clock timeout)."""
    err = validate_user_sql(sql)
    if err:
        return QueryResult(None, 0.0, False, err)

    start = time.perf_counter()
    # Abort long-running statements: SQLite calls this every N VM instructions.
    con.set_progress_handler(lambda: 1 if time.perf_counter() - start > PLAYGROUND_TIMEOUT_S else 0, 20_000)
    try:
        cur = con.execute(_strip_comments(sql).strip().rstrip(";"))
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(MAX_PLAYGROUND_ROWS + 1)
        truncated = len(rows) > MAX_PLAYGROUND_ROWS
        df = pd.DataFrame(rows[:MAX_PLAYGROUND_ROWS], columns=cols)
        return QueryResult(df, (time.perf_counter() - start) * 1000, truncated)
    except sqlite3.OperationalError as exc:
        msg = "Query timed out (limit %.0fs) - add a WHERE / LIMIT." % PLAYGROUND_TIMEOUT_S \
            if "interrupted" in str(exc).lower() else f"SQL error: {exc}"
        return QueryResult(None, (time.perf_counter() - start) * 1000, False, msg)
    except sqlite3.Error as exc:
        return QueryResult(None, (time.perf_counter() - start) * 1000, False, f"SQL error: {exc}")
    finally:
        con.set_progress_handler(None, 0)


# --------------------------------------------------------------------------
# Query library (parsed from the .sql deliverable)
# --------------------------------------------------------------------------
@dataclass
class NamedQuery:
    qid: str
    title: str
    category: str
    description: str
    insight: str
    sql: str


_META = re.compile(r"^--\s*@(\w+):\s*(.*)$")


def load_query_library(path: Path = cfg.ANALYSIS_SQL) -> list[NamedQuery]:
    """Parse blocks of the form::

        -- @id: Q07
        -- @title: ...
        -- @category: ...
        -- @description: ...
        -- @insight: ...
        SELECT ...;

    Blocks are separated by a line containing only ``-- ====``.
    """
    text = path.read_text(encoding="utf-8")
    queries: list[NamedQuery] = []
    for block in re.split(r"^--\s*={4,}.*$", text, flags=re.M):
        meta: dict[str, str] = {}
        body: list[str] = []
        for line in block.splitlines():
            m = _META.match(line.strip())
            if m:
                meta[m.group(1)] = m.group(2).strip()
            elif not (line.strip().startswith("--") and not body):
                body.append(line)
        sql = "\n".join(body).strip()
        if "id" in meta and sql:
            queries.append(NamedQuery(meta["id"], meta.get("title", ""), meta.get("category", "General"),
                                      meta.get("description", ""), meta.get("insight", ""), sql))
    return queries
