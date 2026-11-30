/* =====================================================================
   PulseIQ  |  01_schema_and_views.sql
   ---------------------------------------------------------------------
   Purpose : Defines the relational (star-schema) model for the PhonePe
             Pulse data, plus the analytical VIEWS that every dashboard,
             SQL query and Power BI model is built on.
   Engine  : SQLite 3.25+ (window functions required)
   Run by  : etl/preprocess.py  (creates tables -> bulk loads -> views)

   MODEL
     dim_state ──┐                      dim_period ──┐
                 ├── fact_agg_transaction            ├── fact_agg_user
                 ├── fact_map_transaction            ├── fact_map_user
                 └── fact_top_transaction            └── fact_top_user

   IMPORTANT DOMAIN NOTES
     * txn_amount is in INR (rupees).  Views expose *_cr (crore = 1e7).
     * registered_users is a CUMULATIVE snapshot at quarter end.  It must
       never be SUMmed across quarters; use the Q4 (year-end) snapshot.
     * txn_count / txn_amount are FLOWS and can be summed over time.
   ===================================================================== */

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- 1. DIMENSIONS
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_state (
    state_id   INTEGER PRIMARY KEY,
    state      TEXT    NOT NULL UNIQUE,
    region     TEXT    NOT NULL,              -- analyst-defined zone
    is_ut      INTEGER NOT NULL CHECK (is_ut IN (0, 1)),
    latitude   REAL,
    longitude  REAL
);

CREATE TABLE IF NOT EXISTS dim_period (
    period_id        INTEGER PRIMARY KEY,     -- year*10 + quarter, e.g. 20183
    year             INTEGER NOT NULL,
    quarter          INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    period_label     TEXT    NOT NULL,        -- '2018 Q3'
    quarter_end_date TEXT    NOT NULL,        -- ISO date
    period_index     INTEGER NOT NULL         -- 1..20, handy for trend maths
);

-- ---------------------------------------------------------------------
-- 2. FACT TABLES  (grain stated beside each table)
-- ---------------------------------------------------------------------
-- grain: state x quarter x transaction type
CREATE TABLE IF NOT EXISTS fact_agg_transaction (
    state_id   INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id  INTEGER NOT NULL REFERENCES dim_period(period_id),
    trans_type TEXT    NOT NULL,
    txn_count  INTEGER NOT NULL CHECK (txn_count >= 0),
    txn_amount REAL    NOT NULL CHECK (txn_amount >= 0),
    PRIMARY KEY (state_id, period_id, trans_type)
);

-- grain: state x quarter x mobile brand
CREATE TABLE IF NOT EXISTS fact_agg_user (
    state_id    INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id   INTEGER NOT NULL REFERENCES dim_period(period_id),
    brand       TEXT    NOT NULL,
    user_count  INTEGER NOT NULL CHECK (user_count >= 0),
    brand_share REAL    NOT NULL,             -- fraction of the state's users
    PRIMARY KEY (state_id, period_id, brand)
);

-- grain: state x quarter x district
CREATE TABLE IF NOT EXISTS fact_map_transaction (
    state_id   INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id  INTEGER NOT NULL REFERENCES dim_period(period_id),
    district   TEXT    NOT NULL,
    txn_count  INTEGER NOT NULL,
    txn_amount REAL    NOT NULL,
    PRIMARY KEY (state_id, period_id, district)
);

CREATE TABLE IF NOT EXISTS fact_map_user (
    state_id         INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id        INTEGER NOT NULL REFERENCES dim_period(period_id),
    district         TEXT    NOT NULL,
    registered_users INTEGER NOT NULL,
    PRIMARY KEY (state_id, period_id, district)
);

-- "Top" tables = PhonePe's own top-district leaderboards per state & quarter
CREATE TABLE IF NOT EXISTS fact_top_transaction (
    state_id   INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id  INTEGER NOT NULL REFERENCES dim_period(period_id),
    district   TEXT    NOT NULL,
    txn_count  INTEGER NOT NULL,
    txn_amount REAL    NOT NULL,
    PRIMARY KEY (state_id, period_id, district)
);

CREATE TABLE IF NOT EXISTS fact_top_user (
    state_id         INTEGER NOT NULL REFERENCES dim_state(state_id),
    period_id        INTEGER NOT NULL REFERENCES dim_period(period_id),
    district         TEXT    NOT NULL,
    registered_users INTEGER NOT NULL,
    PRIMARY KEY (state_id, period_id, district)
);

-- Data-integrity register: districts whose 2022 Q3 volumes show an
-- unexplained step-change (see queries Q36-Q38 for the detection rule).
CREATE TABLE IF NOT EXISTS dq_flagged_district (
    state_id INTEGER NOT NULL REFERENCES dim_state(state_id),
    district TEXT    NOT NULL,
    reason   TEXT    NOT NULL,
    PRIMARY KEY (state_id, district)
);

-- ---------------------------------------------------------------------
-- 3. INDEXES  (speed up the joins/filters used by the dashboard)
-- ---------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS ix_fat_period ON fact_agg_transaction(period_id, trans_type);
CREATE INDEX IF NOT EXISTS ix_fau_period ON fact_agg_user(period_id, brand);
CREATE INDEX IF NOT EXISTS ix_fmt_period ON fact_map_transaction(period_id, state_id);
CREATE INDEX IF NOT EXISTS ix_fmu_period ON fact_map_user(period_id, state_id);

-- ---------------------------------------------------------------------
-- 4. ANALYTICAL VIEWS
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_state_quarter;
CREATE VIEW v_state_quarter AS
/* One row per state x quarter: transactions + registered users + ratios. */
WITH txn AS (
    SELECT state_id, period_id,
           SUM(txn_count)  AS txn_count,
           SUM(txn_amount) AS txn_amount
    FROM fact_agg_transaction
    GROUP BY state_id, period_id
),
usr AS (
    SELECT state_id, period_id, SUM(registered_users) AS registered_users
    FROM fact_map_user
    GROUP BY state_id, period_id
)
SELECT s.state, s.region, s.is_ut, s.latitude, s.longitude,
       p.period_id, p.year, p.quarter, p.period_label, p.period_index,
       t.txn_count,
       t.txn_amount,
       ROUND(t.txn_amount / 1e7, 2)                 AS txn_amount_cr,
       u.registered_users,
       ROUND(t.txn_amount * 1.0 / t.txn_count, 2)   AS avg_ticket_inr,
       ROUND(t.txn_count  * 1.0 / u.registered_users, 3) AS txn_per_user
FROM txn t
JOIN dim_state  s ON s.state_id  = t.state_id
JOIN dim_period p ON p.period_id = t.period_id
LEFT JOIN usr   u ON u.state_id  = t.state_id AND u.period_id = t.period_id;

DROP VIEW IF EXISTS v_national_quarter;
CREATE VIEW v_national_quarter AS
/* One row per quarter for all of India. */
SELECT period_id, year, quarter, period_label, period_index,
       SUM(txn_count)                               AS txn_count,
       SUM(txn_amount)                              AS txn_amount,
       ROUND(SUM(txn_amount) / 1e7, 2)              AS txn_amount_cr,
       SUM(registered_users)                        AS registered_users,
       ROUND(SUM(txn_amount) * 1.0 / SUM(txn_count), 2)        AS avg_ticket_inr,
       ROUND(SUM(txn_count) * 1.0 / SUM(registered_users), 3)  AS txn_per_user
FROM v_state_quarter
GROUP BY period_id, year, quarter, period_label, period_index;

DROP VIEW IF EXISTS v_state_year;
CREATE VIEW v_state_year AS
/* One row per state x year.  Flows are summed; users use the Q4 snapshot. */
SELECT state, region, year,
       SUM(txn_count)                                   AS txn_count,
       SUM(txn_amount)                                  AS txn_amount,
       ROUND(SUM(txn_amount) / 1e7, 2)                  AS txn_amount_cr,
       MAX(CASE WHEN quarter = 4 THEN registered_users END) AS year_end_users,
       ROUND(SUM(txn_amount) * 1.0 / SUM(txn_count), 2) AS avg_ticket_inr
FROM v_state_quarter
GROUP BY state, region, year;

DROP VIEW IF EXISTS v_national_year;
CREATE VIEW v_national_year AS
SELECT year,
       SUM(txn_count)                                   AS txn_count,
       SUM(txn_amount)                                  AS txn_amount,
       ROUND(SUM(txn_amount) / 1e7, 2)                  AS txn_amount_cr,
       SUM(year_end_users)                              AS year_end_users,
       ROUND(SUM(txn_amount) * 1.0 / SUM(txn_count), 2) AS avg_ticket_inr
FROM v_state_year
GROUP BY year;

DROP VIEW IF EXISTS v_trans_type_quarter;
CREATE VIEW v_trans_type_quarter AS
/* State x quarter x transaction type, denormalised. */
SELECT s.state, s.region, p.year, p.quarter, p.period_label, p.period_id,
       f.trans_type, f.txn_count, f.txn_amount,
       ROUND(f.txn_amount / 1e7, 2) AS txn_amount_cr,
       ROUND(f.txn_amount * 1.0 / f.txn_count, 2) AS avg_ticket_inr
FROM fact_agg_transaction f
JOIN dim_state  s ON s.state_id  = f.state_id
JOIN dim_period p ON p.period_id = f.period_id;

DROP VIEW IF EXISTS v_brand_quarter;
CREATE VIEW v_brand_quarter AS
/* State x quarter x handset brand, denormalised. */
SELECT s.state, s.region, p.year, p.quarter, p.period_label, p.period_id,
       f.brand, f.user_count, f.brand_share
FROM fact_agg_user f
JOIN dim_state  s ON s.state_id  = f.state_id
JOIN dim_period p ON p.period_id = f.period_id;

DROP VIEW IF EXISTS v_district_quarter;
CREATE VIEW v_district_quarter AS
/* District x quarter: transactions joined to registered users. */
SELECT s.state, s.region, p.year, p.quarter, p.period_label, p.period_id,
       t.district, t.txn_count, t.txn_amount,
       ROUND(t.txn_amount / 1e7, 2) AS txn_amount_cr,
       u.registered_users,
       ROUND(t.txn_count * 1.0 / NULLIF(u.registered_users, 0), 3) AS txn_per_user
FROM fact_map_transaction t
JOIN dim_state  s ON s.state_id  = t.state_id
JOIN dim_period p ON p.period_id = t.period_id
LEFT JOIN fact_map_user u
       ON u.state_id = t.state_id AND u.period_id = t.period_id
      AND u.district = t.district;

DROP VIEW IF EXISTS v_top_districts;
CREATE VIEW v_top_districts AS
/* PhonePe 'top' leaderboards: transactions and users side by side. */
SELECT s.state, p.year, p.quarter, p.period_label, p.period_id,
       t.district, t.txn_count, t.txn_amount,
       ROUND(t.txn_amount / 1e7, 2) AS txn_amount_cr,
       u.registered_users
FROM fact_top_transaction t
JOIN dim_state  s ON s.state_id  = t.state_id
JOIN dim_period p ON p.period_id = t.period_id
LEFT JOIN fact_top_user u
       ON u.state_id = t.state_id AND u.period_id = t.period_id
      AND u.district = t.district;

DROP VIEW IF EXISTS v_state_quarter_adj;
CREATE VIEW v_state_quarter_adj AS
/* Same shape as v_state_quarter, but EXCLUDING every district registered in
   dq_flagged_district (in ALL periods, so growth rates stay like-for-like).
   Built from district-level facts; totals reconcile with the aggregated
   tables when nothing is excluded (see Q03). */
WITH txn AS (
    SELECT t.state_id, t.period_id,
           SUM(t.txn_count) AS txn_count, SUM(t.txn_amount) AS txn_amount
    FROM fact_map_transaction t
    WHERE NOT EXISTS (SELECT 1 FROM dq_flagged_district f
                      WHERE f.state_id = t.state_id AND f.district = t.district)
    GROUP BY t.state_id, t.period_id
), usr AS (
    SELECT u.state_id, u.period_id, SUM(u.registered_users) AS registered_users
    FROM fact_map_user u
    WHERE NOT EXISTS (SELECT 1 FROM dq_flagged_district f
                      WHERE f.state_id = u.state_id AND f.district = u.district)
    GROUP BY u.state_id, u.period_id
)
SELECT s.state, s.region, s.is_ut, s.latitude, s.longitude,
       p.period_id, p.year, p.quarter, p.period_label, p.period_index,
       t.txn_count, t.txn_amount,
       ROUND(t.txn_amount / 1e7, 2) AS txn_amount_cr,
       u.registered_users,
       ROUND(t.txn_amount * 1.0 / t.txn_count, 2)        AS avg_ticket_inr,
       ROUND(t.txn_count  * 1.0 / u.registered_users, 3) AS txn_per_user
FROM txn t
JOIN dim_state  s ON s.state_id  = t.state_id
JOIN dim_period p ON p.period_id = t.period_id
LEFT JOIN usr   u ON u.state_id  = t.state_id AND u.period_id = t.period_id;

DROP VIEW IF EXISTS v_national_quarter_adj;
CREATE VIEW v_national_quarter_adj AS
SELECT period_id, year, quarter, period_label, period_index,
       SUM(txn_count)                                 AS txn_count,
       SUM(txn_amount)                                AS txn_amount,
       ROUND(SUM(txn_amount) / 1e7, 2)                AS txn_amount_cr,
       SUM(registered_users)                          AS registered_users,
       ROUND(SUM(txn_amount) * 1.0 / SUM(txn_count), 2)       AS avg_ticket_inr,
       ROUND(SUM(txn_count) * 1.0 / SUM(registered_users), 3) AS txn_per_user
FROM v_state_quarter_adj
GROUP BY period_id, year, quarter, period_label, period_index;
