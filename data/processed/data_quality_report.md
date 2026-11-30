# PulseIQ - Data Quality Report

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | agg_txn: no null values | **PASS** | 0 nulls in 3,594 rows |
| 2 | agg_user: no null values | **PASS** | 0 nulls in 6,732 rows |
| 3 | map_txn: no null values | **PASS** | 0 nulls in 14,636 rows |
| 4 | map_user: no null values | **PASS** | 0 nulls in 14,640 rows |
| 5 | top_txn: no null values | **PASS** | 0 nulls in 5,920 rows |
| 6 | top_user: no null values | **PASS** | 0 nulls in 5,920 rows |
| 7 | agg_txn: unique grain ['state', 'period_id', 'trans_type'] | **PASS** | 0 duplicate keys |
| 8 | agg_user: unique grain ['state', 'period_id', 'brand'] | **PASS** | 0 duplicate keys |
| 9 | map_txn: unique grain ['state', 'period_id', 'district'] | **PASS** | 0 duplicate keys |
| 10 | map_user: unique grain ['state', 'period_id', 'district'] | **PASS** | 0 duplicate keys |
| 11 | top_txn: unique grain ['state', 'period_id', 'district'] | **PASS** | 0 duplicate keys |
| 12 | top_user: unique grain ['state', 'period_id', 'district'] | **PASS** | 0 duplicate keys |
| 13 | agg_txn == map_txn (counts) | **PASS** | 0 state-quarters differ |
| 14 | agg_txn == map_txn (amount, tol. Rs 1) | **PASS** | 0 state-quarters differ |
| 15 | agg_user == map_user (registered users) | **PASS** | 0 of 612 overlapping state-quarters differ |
| 16 | transaction coverage 36 states x 20 quarters | **PASS** | 720 of 720 state-quarters present |
| 17 | aggregated_user coverage | **PASS** | brand-level user data ends at 2022 Q1 (registered users for later quarters come from map_user) |
| 18 | district keys: users without transactions (info) | **PASS** | 4 district-quarters have users but no transactions (kept, LEFT JOIN) |
