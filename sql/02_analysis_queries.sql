/* =====================================================================
   PulseIQ  |  02_analysis_queries.sql
   ---------------------------------------------------------------------
   38 business-intelligence queries on the PhonePe Pulse star schema.
   Every block carries machine-readable metadata (-- @id, @title ...)
   which the Streamlit "SQL Playground" parses into its query library.

   SECTIONS
     A  Data-quality, preprocessing & integrity   Q01 - Q04, Q36 - Q38
     B  National KPIs, growth (YoY / QoQ / CAGR)  Q05 - Q10
     C  Geography (states & regions)              Q11 - Q19
     D  Transaction-type analytics                Q20 - Q24
     E  Device / brand analytics                  Q25 - Q27
     F  District deep-dives                       Q28 - Q32
     G  Seasonality, Pareto & forecasting         Q33 - Q35

   SQL techniques showcased: CTEs, window functions (LAG, LEAD, RANK,
   ROW_NUMBER, NTILE, running SUM/AVG), conditional aggregation (pivots),
   UNION ALL, anti-joins (NOT EXISTS), CAGR via POW(), least-squares
   regression in pure SQL, HHI concentration, z-score outlier detection.
   Money columns are INR; "_cr" columns are crore (1 crore = 10,000,000 INR).
   ===================================================================== */

-- ============================================================
-- @id: Q01
-- @title: Row counts of every table
-- @category: A. Data quality
-- @description: First sanity check after loading - are all six fact tables and two dimensions populated?
-- @insight: 36 states x 20 quarters = 720 state-quarters in the transaction facts. Brand-level user data (fact_agg_user) is smaller because it stops at 2022 Q1.
SELECT 'dim_state' AS table_name, COUNT(*) AS row_count FROM dim_state
UNION ALL SELECT 'dim_period',            COUNT(*) FROM dim_period
UNION ALL SELECT 'fact_agg_transaction',  COUNT(*) FROM fact_agg_transaction
UNION ALL SELECT 'fact_agg_user',         COUNT(*) FROM fact_agg_user
UNION ALL SELECT 'fact_map_transaction',  COUNT(*) FROM fact_map_transaction
UNION ALL SELECT 'fact_map_user',         COUNT(*) FROM fact_map_user
UNION ALL SELECT 'fact_top_transaction',  COUNT(*) FROM fact_top_transaction
UNION ALL SELECT 'fact_top_user',         COUNT(*) FROM fact_top_user;

-- ============================================================
-- @id: Q02
-- @title: State coverage per quarter
-- @category: A. Data quality
-- @description: Every quarter should contain all 36 states/UTs. Any quarter with fewer is a coverage gap.
-- @insight: All 20 quarters contain all 36 states/UTs and every state-quarter has a user count, so trend charts are not distorted by missing regions.
SELECT period_label,
       COUNT(DISTINCT state)  AS states_reporting,
       COUNT(*)               AS rows_in_view,
       SUM(CASE WHEN registered_users IS NULL THEN 1 ELSE 0 END) AS rows_missing_users
FROM v_state_quarter
GROUP BY period_id, period_label
ORDER BY period_id;

-- ============================================================
-- @id: Q03
-- @title: Reconcile aggregated vs district-level transactions
-- @category: A. Data quality
-- @description: The aggregated table must equal the sum of its district rows. An empty result means PASS.
-- @insight: Zero rows = PASS. The aggregated and district-level extracts agree exactly on counts and within Rs 1 on amounts, so either can be used.
WITH agg AS (
    SELECT state_id, period_id, SUM(txn_count) AS c, SUM(txn_amount) AS a
    FROM fact_agg_transaction GROUP BY state_id, period_id
), mp AS (
    SELECT state_id, period_id, SUM(txn_count) AS c, SUM(txn_amount) AS a
    FROM fact_map_transaction GROUP BY state_id, period_id
)
SELECT s.state, agg.period_id,
       agg.c AS agg_count, mp.c AS map_count,
       ROUND(agg.a - mp.a, 2) AS amount_diff_inr
FROM agg
JOIN mp USING (state_id, period_id)
JOIN dim_state s USING (state_id)
WHERE agg.c <> mp.c OR ABS(agg.a - mp.a) > 1.0;

-- ============================================================
-- @id: Q04
-- @title: Cumulative-user sanity check (should never fall)
-- @category: A. Data quality
-- @description: registered_users is a cumulative snapshot, so a quarter-on-quarter decrease would indicate a data error.
-- @insight: Zero rows = PASS: cumulative registered users never decrease in any state, confirming they are true snapshots (never sum them across quarters).
WITH x AS (
    SELECT state, period_label, registered_users,
           LAG(registered_users) OVER (PARTITION BY state ORDER BY period_id) AS prev_users
    FROM v_state_quarter
)
SELECT state, period_label, prev_users, registered_users,
       registered_users - prev_users AS change
FROM x
WHERE prev_users IS NOT NULL AND registered_users < prev_users
ORDER BY change
LIMIT 25;

-- ============================================================
-- @id: Q05
-- @title: Annual KPI scorecard with YoY growth
-- @category: B. National KPIs
-- @description: Headline KPIs per year - volume, value, average ticket, users, engagement - with YoY growth using LAG().
-- @insight: Value grew ~40x in four years (Rs 1.6 -> 64 lakh crore) but YoY growth slowed from +287% (2019) to +86% (2022) as the base grew. Transactions per user per year rose from 10.6 to 90.6: usage per user, not just user count, drove growth.
SELECT year,
       txn_count,
       txn_amount_cr,
       ROUND(100.0 * (txn_count  - LAG(txn_count)  OVER w) / LAG(txn_count)  OVER w, 1) AS txn_count_yoy_pct,
       ROUND(100.0 * (txn_amount - LAG(txn_amount) OVER w) / LAG(txn_amount) OVER w, 1) AS value_yoy_pct,
       avg_ticket_inr,
       year_end_users,
       ROUND(100.0 * (year_end_users - LAG(year_end_users) OVER w) / LAG(year_end_users) OVER w, 1) AS users_yoy_pct,
       ROUND(txn_count * 1.0 / year_end_users, 1) AS txns_per_user_per_year
FROM v_national_year
WINDOW w AS (ORDER BY year)
ORDER BY year;

-- ============================================================
-- @id: Q06
-- @title: Quarterly trend with QoQ and YoY growth
-- @category: B. National KPIs
-- @description: 20-quarter national trend. QoQ = vs previous quarter, YoY = vs the same quarter a year earlier (LAG 4).
-- @insight: 2020 Q2 (-10.7% QoQ) is the only quarterly decline in five years - the COVID-19 lockdown (began 25 Mar 2020). Growth rebounded +40% QoQ in 2020 Q3. YoY growth in count has cooled from >400% (early 2019) to 82% (2022 Q4).
SELECT period_label,
       txn_count,
       txn_amount_cr,
       ROUND(100.0 * (txn_count - LAG(txn_count, 1) OVER w) / LAG(txn_count, 1) OVER w, 1) AS qoq_count_pct,
       ROUND(100.0 * (txn_count - LAG(txn_count, 4) OVER w) / LAG(txn_count, 4) OVER w, 1) AS yoy_count_pct,
       ROUND(100.0 * (txn_amount - LAG(txn_amount, 4) OVER w) / LAG(txn_amount, 4) OVER w, 1) AS yoy_value_pct
FROM v_national_quarter
WINDOW w AS (ORDER BY period_id)
ORDER BY period_id;

-- ============================================================
-- @id: Q07
-- @title: Compound Annual Growth Rate (CAGR) 2018 -> 2022
-- @category: B. National KPIs
-- @description: CAGR = (end/start)^(1/years) - 1 over 4 years, for transactions, value, users and ticket size.
-- @insight: Transactions compounded at 145.6% p.a. and value at 150.8% p.a., yet users only at 43.5% p.a. and average ticket just 2.1% p.a. Growth came from usage intensity (more transactions per user), not bigger payments.
WITH a AS (SELECT * FROM v_national_year WHERE year = 2018),
     b AS (SELECT * FROM v_national_year WHERE year = 2022)
SELECT 'Transaction count'  AS metric, a.txn_count  AS start_2018, b.txn_count  AS end_2022,
       ROUND(100 * (POW(b.txn_count  * 1.0 / a.txn_count,  1.0 / 4) - 1), 1) AS cagr_pct FROM a, b
UNION ALL
SELECT 'Transaction value (cr)', a.txn_amount_cr, b.txn_amount_cr,
       ROUND(100 * (POW(b.txn_amount_cr / a.txn_amount_cr, 1.0 / 4) - 1), 1) FROM a, b
UNION ALL
SELECT 'Registered users (year-end)', a.year_end_users, b.year_end_users,
       ROUND(100 * (POW(b.year_end_users * 1.0 / a.year_end_users, 1.0 / 4) - 1), 1) FROM a, b
UNION ALL
SELECT 'Average ticket (INR)', a.avg_ticket_inr, b.avg_ticket_inr,
       ROUND(100 * (POW(b.avg_ticket_inr / a.avg_ticket_inr, 1.0 / 4) - 1), 1) FROM a, b;

-- ============================================================
-- @id: Q08
-- @title: User engagement - transactions per registered user
-- @category: B. National KPIs
-- @description: Quarterly transactions divided by cumulative registered users, with a 4-quarter moving average to smooth seasonality.
-- @insight: Engagement rose ~9.7x - from 2.9 to 27.7 transactions per registered user per quarter - strong evidence users are habitually using the app, not just installing it.
SELECT period_label, registered_users, txn_count, txn_per_user,
       ROUND(AVG(txn_per_user) OVER (ORDER BY period_id ROWS BETWEEN 3 PRECEDING AND CURRENT ROW), 2) AS txn_per_user_4q_avg
FROM v_national_quarter
ORDER BY period_id;

-- ============================================================
-- @id: Q09
-- @title: Cumulative value processed and share of 5-year total
-- @category: B. National KPIs
-- @description: Running total (window SUM) of value by quarter and each quarter's share of the whole period.
-- @insight: 2022 alone contributed ~53% of all value processed in the five years: the last 4 of 20 quarters carry more than half the total - classic exponential adoption.
SELECT period_label, txn_amount_cr,
       ROUND(SUM(txn_amount_cr) OVER (ORDER BY period_id), 0) AS cumulative_value_cr,
       ROUND(100.0 * txn_amount_cr / SUM(txn_amount_cr) OVER (), 2) AS pct_of_5yr_total,
       ROUND(100.0 * SUM(txn_amount_cr) OVER (ORDER BY period_id) / SUM(txn_amount_cr) OVER (), 1) AS cumulative_pct
FROM v_national_quarter
ORDER BY period_id;

-- ============================================================
-- @id: Q10
-- @title: Quarters where growth stalled or reversed
-- @category: B. National KPIs
-- @description: Lists quarters whose QoQ growth in transaction count fell below 15% - the weakest momentum points.
-- @insight: 2020 Q2 is the only decline (-10.7%); 2020 Q1 (+11.1%) was already soft as the lockdown began on 25 March, and 2021 Q2 (+14.0%) coincides with the second COVID wave. The 2022 slow quarters reflect a very large base, not a shock.
WITH g AS (
    SELECT period_label, period_id, txn_count,
           100.0 * (txn_count - LAG(txn_count) OVER (ORDER BY period_id)) / LAG(txn_count) OVER (ORDER BY period_id) AS qoq
    FROM v_national_quarter
)
SELECT period_label, txn_count, ROUND(qoq, 1) AS qoq_pct,
       CASE WHEN qoq < 0 THEN 'Decline' ELSE 'Slow' END AS flag
FROM g
WHERE qoq IS NOT NULL AND qoq < 15
ORDER BY qoq;

-- ============================================================
-- @id: Q11
-- @title: Top 10 states by value (2022) with Pareto share
-- @category: C. Geography
-- @description: Ranks states by 2022 transaction value, with each state's share and the cumulative share.
-- @insight: Top-5 states hold 53.9% and top-10 hold 80.0% of 2022 value. Telangana ranks #1 (14.5% of value with only 5.9% of users) - Q36-Q38 show this is driven by Hyderabad.
SELECT RANK() OVER (ORDER BY txn_amount DESC) AS rnk,
       state, region, txn_amount_cr, txn_count,
       ROUND(100.0 * txn_amount / SUM(txn_amount) OVER (), 2) AS share_pct,
       ROUND(100.0 * SUM(txn_amount) OVER (ORDER BY txn_amount DESC) / SUM(txn_amount) OVER (), 2) AS cumulative_share_pct
FROM v_state_year
WHERE year = 2022
ORDER BY txn_amount DESC
LIMIT 10;

-- ============================================================
-- @id: Q12
-- @title: Regional scorecard 2018 vs 2022
-- @category: C. Geography
-- @description: Value, share and 4-year CAGR for each region, using conditional aggregation to pivot years.
-- @insight: South gained 5.7 pp of share (33.2% -> 38.9%, partly the Hyderabad effect - see Q38); East (-2.5 pp) and North (-2.3 pp) lost share. North-East grew fast (155% CAGR) but from a 1.2% base and is still only 1.3%.
WITH r AS (
    SELECT region,
           SUM(CASE WHEN year = 2018 THEN txn_amount END) AS v18,
           SUM(CASE WHEN year = 2022 THEN txn_amount END) AS v22
    FROM v_state_year GROUP BY region
)
SELECT region,
       ROUND(v18 / 1e7, 0) AS value_2018_cr,
       ROUND(v22 / 1e7, 0) AS value_2022_cr,
       ROUND(100.0 * v18 / SUM(v18) OVER (), 1) AS share_2018_pct,
       ROUND(100.0 * v22 / SUM(v22) OVER (), 1) AS share_2022_pct,
       ROUND(100.0 * v22 / SUM(v22) OVER () - 100.0 * v18 / SUM(v18) OVER (), 1) AS share_change_pp,
       ROUND(100 * (POW(v22 / v18, 1.0 / 4) - 1), 1) AS cagr_pct
FROM r
ORDER BY v22 DESC;

-- ============================================================
-- @id: Q13
-- @title: Fastest-growing states (value CAGR 2018-2022)
-- @category: C. Geography
-- @description: Ranks states by CAGR; ignores states with a tiny 2018 base (< Rs 10 crore) to avoid noisy percentages.
-- @insight: Telangana tops the large states at 198% CAGR, followed by Rajasthan (174%), Assam (164%), Madhya Pradesh (163%) and Bihar (160%): the growth frontier moved to the Hindi belt and Assam. Tiny UTs (A&N, Ladakh) rank only because of very small 2018 bases.
WITH s AS (
    SELECT state, region,
           SUM(CASE WHEN year = 2018 THEN txn_amount END) AS v18,
           SUM(CASE WHEN year = 2022 THEN txn_amount END) AS v22
    FROM v_state_year GROUP BY state, region
)
SELECT RANK() OVER (ORDER BY POW(v22 / v18, 0.25) DESC) AS rnk,
       state, region,
       ROUND(v18 / 1e7, 1) AS value_2018_cr,
       ROUND(v22 / 1e7, 1) AS value_2022_cr,
       ROUND(100 * (POW(v22 / v18, 0.25) - 1), 1) AS cagr_pct
FROM s
WHERE v18 >= 1e8
ORDER BY cagr_pct DESC
LIMIT 15;

-- ============================================================
-- @id: Q14
-- @title: Rank movement 2018 -> 2022 and share of absolute growth
-- @category: C. Geography
-- @description: Compares each state's rank by value in 2018 and 2022 and how much of India's total growth it contributed.
-- @insight: Telangana and Rajasthan each climbed 4 places (5->1, 9->5). Telangana supplied 14.7% of India's absolute growth, Andhra Pradesh 8.7% and Rajasthan 7.6%. Madhya Pradesh, Bihar and Assam each gained 3-4 places.
WITH s AS (
    SELECT state,
           SUM(CASE WHEN year = 2018 THEN txn_amount END) AS v18,
           SUM(CASE WHEN year = 2022 THEN txn_amount END) AS v22
    FROM v_state_year GROUP BY state
), r AS (
    SELECT state, v18, v22,
           RANK() OVER (ORDER BY v18 DESC) AS rank_2018,
           RANK() OVER (ORDER BY v22 DESC) AS rank_2022
    FROM s
)
SELECT state, rank_2018, rank_2022, rank_2018 - rank_2022 AS places_gained,
       ROUND(100.0 * (v22 - v18) / (SUM(v22) OVER () - SUM(v18) OVER ()), 2) AS pct_of_national_growth
FROM r
ORDER BY places_gained DESC
LIMIT 15;

-- ============================================================
-- @id: Q15
-- @title: Average ticket size by state (2022)
-- @category: C. Geography
-- @description: Rupees per transaction. High values suggest large P2P/merchant transfers, low values suggest micro-payments.
-- @insight: Highest tickets are in small North-East states, Ladakh and island UTs (Rs 2,200-3,050 vs Rs 1,635 nationally). These are ~82-86% P2P by value vs 78% nationally - transfers/remittances rather than small merchant payments; ticket size follows the P2P share.
SELECT state, region, txn_count, txn_amount_cr, avg_ticket_inr,
       RANK() OVER (ORDER BY avg_ticket_inr DESC) AS ticket_rank
FROM v_state_year
WHERE year = 2022 AND txn_count > 1000000
ORDER BY avg_ticket_inr DESC;

-- ============================================================
-- @id: Q16
-- @title: Engagement ranking - transactions per user (2022 Q4)
-- @category: C. Geography
-- @description: Latest-quarter transactions per registered user, bucketed into quartiles with NTILE(4).
-- @insight: Engagement spans ~29x: Telangana 70.9 txns/user/quarter vs Lakshadweep 2.5 (India 27.7). Excluding Hyderabad, Telangana falls to 33.1; Madhya Pradesh's #2 rank (39.2) falls to 29.3 without Chhindwara.
SELECT state, region, registered_users, txn_count, txn_per_user,
       NTILE(4) OVER (ORDER BY txn_per_user DESC) AS engagement_quartile,
       RANK()   OVER (ORDER BY txn_per_user DESC) AS engagement_rank
FROM v_state_quarter
WHERE period_id = 20224
ORDER BY txn_per_user DESC;

-- ============================================================
-- @id: Q17
-- @title: State segmentation matrix (scale x engagement)
-- @category: C. Geography
-- @description: Splits states at the median on users (scale) and txns/user (engagement) to form four strategic segments.
-- @insight: 13 'Stars' incl. Maharashtra, UP, Karnataka. 'Sleeping giants' (many users, below-median usage): West Bengal, Tamil Nadu, Gujarat, Kerala, Punjab - rich, well-banked states where PhonePe users transact less often. Hypothesis: competition from other UPI apps/cards (PhonePe-only data cannot confirm). Activating them is the biggest upside.
WITH base AS (
    SELECT state, region, registered_users, txn_per_user,
           NTILE(2) OVER (ORDER BY registered_users DESC) AS user_half,
           NTILE(2) OVER (ORDER BY txn_per_user     DESC) AS engage_half
    FROM v_state_quarter WHERE period_id = 20224
)
SELECT CASE WHEN user_half = 1 AND engage_half = 1 THEN '1. Stars (big & engaged)'
            WHEN user_half = 1 AND engage_half = 2 THEN '2. Sleeping giants (big, low engagement)'
            WHEN user_half = 2 AND engage_half = 1 THEN '3. Rising niches (small, engaged)'
            ELSE '4. Early-stage (small & low engagement)' END AS segment,
       state, region, registered_users, txn_per_user
FROM base
ORDER BY segment, registered_users DESC;

-- ============================================================
-- @id: Q18
-- @title: Market concentration over time (HHI & Top-5 share)
-- @category: C. Geography
-- @description: Herfindahl-Hirschman Index of state value shares (0-10,000) and the Top-5 share, per year.
-- @insight: Concentration rose 2018-2020 (HHI 675 -> 807, top-5 45% -> 55%) then plateaued (HHI 801, top-5 53.9% in 2022). Digital payments are not decentralising - the geographic mix is stable. 2022 is inflated by the Hyderabad effect.
WITH sh AS (
    SELECT year, state,
           100.0 * txn_amount / SUM(txn_amount) OVER (PARTITION BY year) AS share_pct,
           RANK() OVER (PARTITION BY year ORDER BY txn_amount DESC) AS rnk
    FROM v_state_year
)
SELECT year,
       ROUND(SUM(share_pct * share_pct), 0) AS hhi,
       ROUND(SUM(CASE WHEN rnk <= 5  THEN share_pct END), 1) AS top5_share_pct,
       ROUND(SUM(CASE WHEN rnk <= 10 THEN share_pct END), 1) AS top10_share_pct
FROM sh
GROUP BY year
ORDER BY year;

-- ============================================================
-- @id: Q19
-- @title: Statistical anomaly detection on state QoQ growth
-- @category: C. Geography
-- @description: Computes each state's QoQ value growth, then flags observations more than 3 standard deviations from that state's own mean (z-score).
-- @insight: All 11 flagged points are in 2018 Q2-Q3 (launch ramp from tiny bases, e.g. Ladakh +278%). After 2018 no state breaches 3 sigma on its own history - the real 2022 anomalies only appear at district level (Q36).
WITH g AS (
    SELECT state, period_label, period_id, txn_amount,
           100.0 * (txn_amount - LAG(txn_amount) OVER (PARTITION BY state ORDER BY period_id))
                 / LAG(txn_amount) OVER (PARTITION BY state ORDER BY period_id) AS qoq
    FROM v_state_quarter
), st AS (
    SELECT *, AVG(qoq) OVER (PARTITION BY state) AS mu,
              AVG(qoq * qoq) OVER (PARTITION BY state) AS mu2
    FROM g WHERE qoq IS NOT NULL
)
SELECT state, period_label, ROUND(qoq, 1) AS qoq_pct,
       ROUND((qoq - mu) / NULLIF(SQRT(mu2 - mu * mu), 0), 2) AS z_score
FROM st
WHERE ABS((qoq - mu) / NULLIF(SQRT(mu2 - mu * mu), 0)) > 3
ORDER BY ABS((qoq - mu) / NULLIF(SQRT(mu2 - mu * mu), 0)) DESC
LIMIT 20;

-- ============================================================
-- @id: Q20
-- @title: Transaction-type mix by year (count & value share)
-- @category: D. Transaction types
-- @description: Share of each payment category in total count and total value per year.
-- @insight: Recharge & bill payments fell from 36.9% of transactions (2018) to 9.0% (2022) while merchant payments rose from 10.4% to 52.7% - merchants are now the MAJORITY of transactions by count. P2P still carries 77.9% of value (down from 88.3%).
SELECT year, trans_type,
       SUM(txn_count) AS txn_count,
       ROUND(SUM(txn_amount) / 1e7, 0) AS value_cr,
       ROUND(100.0 * SUM(txn_count)  / SUM(SUM(txn_count))  OVER (PARTITION BY year), 1) AS count_share_pct,
       ROUND(100.0 * SUM(txn_amount) / SUM(SUM(txn_amount)) OVER (PARTITION BY year), 1) AS value_share_pct
FROM v_trans_type_quarter
GROUP BY year, trans_type
ORDER BY year, value_share_pct DESC;

-- ============================================================
-- @id: Q21
-- @title: Average ticket size by transaction type and year
-- @category: D. Transaction types
-- @description: Rupees per transaction for each category, pivoted by year with conditional aggregation.
-- @insight: P2P tickets (Rs 3,337 in 2022) are ~5.8x merchant tickets (Rs 577): P2P carries the VALUE, merchants carry the FREQUENCY. Recharge tickets more than doubled since 2018 (Rs 275 -> Rs 629).
SELECT trans_type,
       ROUND(SUM(CASE WHEN year = 2018 THEN txn_amount END) / SUM(CASE WHEN year = 2018 THEN txn_count END), 0) AS ticket_2018,
       ROUND(SUM(CASE WHEN year = 2019 THEN txn_amount END) / SUM(CASE WHEN year = 2019 THEN txn_count END), 0) AS ticket_2019,
       ROUND(SUM(CASE WHEN year = 2020 THEN txn_amount END) / SUM(CASE WHEN year = 2020 THEN txn_count END), 0) AS ticket_2020,
       ROUND(SUM(CASE WHEN year = 2021 THEN txn_amount END) / SUM(CASE WHEN year = 2021 THEN txn_count END), 0) AS ticket_2021,
       ROUND(SUM(CASE WHEN year = 2022 THEN txn_amount END) / SUM(CASE WHEN year = 2022 THEN txn_count END), 0) AS ticket_2022
FROM v_trans_type_quarter
GROUP BY trans_type
ORDER BY ticket_2022 DESC;

-- ============================================================
-- @id: Q22
-- @title: Growth of each transaction type (CAGR 2018-2022)
-- @category: D. Transaction types
-- @description: Compound annual growth in count and in value for each payment category.
-- @insight: Merchant payments compounded fastest (268% count / 281% value CAGR). Financial Services transactions shrank in count (-6% CAGR) while value grew 49% - a tiny, high-ticket niche.
WITH t AS (
    SELECT trans_type,
           SUM(CASE WHEN year = 2018 THEN txn_count  END) AS c18,
           SUM(CASE WHEN year = 2022 THEN txn_count  END) AS c22,
           SUM(CASE WHEN year = 2018 THEN txn_amount END) AS v18,
           SUM(CASE WHEN year = 2022 THEN txn_amount END) AS v22
    FROM v_trans_type_quarter GROUP BY trans_type
)
SELECT trans_type,
       ROUND(100 * (POW(c22 * 1.0 / c18, 0.25) - 1), 1) AS count_cagr_pct,
       ROUND(100 * (POW(v22 / v18, 0.25) - 1), 1)       AS value_cagr_pct,
       ROUND(v22 / 1e7, 0) AS value_2022_cr
FROM t
ORDER BY count_cagr_pct DESC;

-- ============================================================
-- @id: Q23
-- @title: Leading state for each transaction type (2022)
-- @category: D. Transaction types
-- @description: RANK() partitioned by transaction type returns the top 3 states in each category.
-- @insight: Leadership differs by use-case: Telangana leads P2P (Rs 7.5 lakh cr) but Maharashtra leads merchant payments (Rs 1.70 lakh cr), recharge/bills and financial services. Maharashtra is the commerce capital; Telangana's lead is transfer-driven.
WITH r AS (
    SELECT trans_type, state, SUM(txn_amount) AS v,
           RANK() OVER (PARTITION BY trans_type ORDER BY SUM(txn_amount) DESC) AS rnk
    FROM v_trans_type_quarter
    WHERE year = 2022
    GROUP BY trans_type, state
)
SELECT trans_type, rnk, state, ROUND(v / 1e7, 0) AS value_cr
FROM r WHERE rnk <= 3
ORDER BY trans_type, rnk;

-- ============================================================
-- @id: Q24
-- @title: Merchant-adoption index by state (2022)
-- @category: D. Transaction types
-- @description: Merchant payments as % of a state's total value - a proxy for retail digitisation maturity.
-- @insight: Goa (25.5%), Himachal Pradesh and Chhattisgarh (23.0%), Chandigarh (22.8%) and Kerala (22.4%) lead on merchant share - tourism/service economies and compact urban markets. Large states cluster at 20-22%.
SELECT state, region,
       ROUND(100.0 * SUM(CASE WHEN trans_type = 'Merchant payments' THEN txn_amount END) / SUM(txn_amount), 1) AS merchant_value_share_pct,
       ROUND(100.0 * SUM(CASE WHEN trans_type = 'Merchant payments' THEN txn_count  END) * 1.0 / SUM(txn_count), 1) AS merchant_count_share_pct,
       ROUND(SUM(txn_amount) / 1e7, 0) AS total_value_cr
FROM v_trans_type_quarter
WHERE year = 2022
GROUP BY state, region
HAVING SUM(txn_count) > 1000000
ORDER BY merchant_value_share_pct DESC
LIMIT 15;

-- ============================================================
-- @id: Q25
-- @title: Handset brand share of users (Q1 snapshots)
-- @category: E. Devices
-- @description: National share of registered users by phone brand at Q1 of each year (brand data ends 2022 Q1).
-- @insight: Five Android brands (Xiaomi, Vivo, Samsung, Oppo, Realme) hold ~84% of users in 2022 Q1; Apple holds only 2.9%. PhonePe's base is a mass-market Android base.
SELECT brand,
       ROUND(100.0 * SUM(CASE WHEN year = 2018 THEN user_count END) / SUM(SUM(CASE WHEN year = 2018 THEN user_count END)) OVER (), 1) AS share_2018,
       ROUND(100.0 * SUM(CASE WHEN year = 2019 THEN user_count END) / SUM(SUM(CASE WHEN year = 2019 THEN user_count END)) OVER (), 1) AS share_2019,
       ROUND(100.0 * SUM(CASE WHEN year = 2020 THEN user_count END) / SUM(SUM(CASE WHEN year = 2020 THEN user_count END)) OVER (), 1) AS share_2020,
       ROUND(100.0 * SUM(CASE WHEN year = 2021 THEN user_count END) / SUM(SUM(CASE WHEN year = 2021 THEN user_count END)) OVER (), 1) AS share_2021,
       ROUND(100.0 * SUM(CASE WHEN year = 2022 THEN user_count END) / SUM(SUM(CASE WHEN year = 2022 THEN user_count END)) OVER (), 1) AS share_2022
FROM v_brand_quarter
WHERE quarter = 1
GROUP BY brand
ORDER BY share_2022 DESC
LIMIT 12;

-- ============================================================
-- @id: Q26
-- @title: Brand winners and losers (share change 2018 -> 2022)
-- @category: E. Devices
-- @description: Percentage-point change in national user share between 2018 Q1 and 2022 Q1.
-- @insight: Vivo (+8.1 pp), Realme (+3.7 pp) and Oppo (+3.6 pp) gained; 'Others' (-5.0), Samsung (-2.8), Lenovo and Motorola lost. Plausibly: budget Android brands with deep offline retail captured the new-user wave.
WITH b AS (
    SELECT brand,
           100.0 * SUM(CASE WHEN period_id = 20181 THEN user_count END) / SUM(SUM(CASE WHEN period_id = 20181 THEN user_count END)) OVER () AS s18,
           100.0 * SUM(CASE WHEN period_id = 20221 THEN user_count END) / SUM(SUM(CASE WHEN period_id = 20221 THEN user_count END)) OVER () AS s22
    FROM v_brand_quarter
    GROUP BY brand
)
SELECT brand, ROUND(s18, 1) AS share_2018_pct, ROUND(s22, 1) AS share_2022_pct,
       ROUND(s22 - s18, 1) AS change_pp
FROM b
WHERE s18 IS NOT NULL AND s22 IS NOT NULL
ORDER BY change_pp DESC;

-- ============================================================
-- @id: Q27
-- @title: Which brand leads in each state? (2022 Q1)
-- @category: E. Devices
-- @description: Picks the #1 brand per state with ROW_NUMBER, then counts how many states each brand leads.
-- @insight: Xiaomi leads 28 of 36 states, Vivo 7 (incl. Gujarat, Rajasthan, Chhattisgarh) and Samsung 1 (Sikkim). Leaders hold only ~25-30% share, so it is a close race.
WITH r AS (
    SELECT state, brand, brand_share,
           ROW_NUMBER() OVER (PARTITION BY state ORDER BY user_count DESC) AS rn
    FROM v_brand_quarter WHERE period_id = 20221
)
SELECT brand AS leading_brand, COUNT(*) AS states_led,
       ROUND(100 * AVG(brand_share), 1) AS avg_share_in_those_states_pct,
       GROUP_CONCAT(state, ', ') AS states
FROM r WHERE rn = 1
GROUP BY brand
ORDER BY states_led DESC;

-- ============================================================
-- @id: Q28
-- @title: Top 15 districts in India by value (2022)
-- @category: F. Districts
-- @description: National leaderboard of districts, with share of India's total value.
-- @insight: Hyderabad (Rs 4.78 lakh cr, 7.4% of India) and Bengaluru Urban (6.0%) are in a league of their own, then Pune and Jaipur. Three Telangana districts (Hyderabad, Rangareddy, Medchal-Malkajgiri) are in the top 10.
SELECT RANK() OVER (ORDER BY SUM(txn_amount) DESC) AS rnk,
       district, state,
       ROUND(SUM(txn_amount) / 1e7, 0) AS value_cr,
       SUM(txn_count) AS txn_count,
       ROUND(100.0 * SUM(txn_amount) / SUM(SUM(txn_amount)) OVER (), 2) AS india_share_pct
FROM v_district_quarter
WHERE year = 2022
GROUP BY district, state
ORDER BY value_cr DESC
LIMIT 15;

-- ============================================================
-- @id: Q29
-- @title: How dependent is each state on its #1 district? (2022)
-- @category: F. Districts
-- @description: Share of a state's value that comes from its single largest district.
-- @insight: Single-engine states: Karnataka (55% from Bengaluru Urban) and Telangana (51% from Hyderabad) are the large ones; small UTs are near 100%. A concentration risk and a clear second-city expansion opportunity.
WITH d AS (
    SELECT state, district, SUM(txn_amount) AS v
    FROM v_district_quarter WHERE year = 2022 GROUP BY state, district
), r AS (
    SELECT state, district, v,
           RANK() OVER (PARTITION BY state ORDER BY v DESC) AS rnk,
           100.0 * v / SUM(v) OVER (PARTITION BY state) AS share
    FROM d
)
SELECT state, district AS top_district, ROUND(v / 1e7, 0) AS value_cr,
       ROUND(share, 1) AS pct_of_state_value
FROM r WHERE rnk = 1
ORDER BY share DESC
LIMIT 15;

-- ============================================================
-- @id: Q30
-- @title: Users vs value - district rank gap (2022 Q4)
-- @category: F. Districts
-- @description: Compares a district's rank by registered users with its rank by transaction value. A positive gap means value outperforms user rank.
-- @insight: Positive-gap districts punch above their user rank: Delhi-Central (user rank 61 -> value rank 5), Salem, Sangareddy, Ajmer, Jodhpur - trading/business hubs where each user moves far more value.
WITH d AS (
    SELECT state, district, registered_users, txn_amount, txn_per_user,
           RANK() OVER (ORDER BY registered_users DESC) AS user_rank,
           RANK() OVER (ORDER BY txn_amount DESC)       AS value_rank
    FROM v_district_quarter
    WHERE period_id = 20224 AND registered_users IS NOT NULL
)
SELECT district, state, user_rank, value_rank, user_rank - value_rank AS rank_gap,
       ROUND(txn_amount / 1e7, 0) AS value_cr, registered_users
FROM d
WHERE user_rank <= 100
ORDER BY rank_gap DESC
LIMIT 15;

-- ============================================================
-- @id: Q31
-- @title: Fastest-growing districts (2021 -> 2022 YoY)
-- @category: F. Districts
-- @description: YoY growth in value, restricted to districts that already processed > Rs 100 cr in 2021 (filters out tiny bases).
-- @insight: Chhindwara (+1,733%) is a data anomaly, not growth (Q36). Several others (Chengalpattu, Mumbai, Durg, Varanasi, Purba Bardhaman) share the same 2022 Q3 step-change signature - interpret with care. Assam districts (Dhubri, Hailakandi, Bongaigaon, ~+170%) look organic.
WITH d AS (
    SELECT district, state,
           SUM(CASE WHEN year = 2021 THEN txn_amount END) AS v21,
           SUM(CASE WHEN year = 2022 THEN txn_amount END) AS v22
    FROM v_district_quarter GROUP BY district, state
)
SELECT district, state, ROUND(v21 / 1e7, 0) AS value_2021_cr, ROUND(v22 / 1e7, 0) AS value_2022_cr,
       ROUND(100.0 * (v22 - v21) / v21, 1) AS yoy_growth_pct
FROM d
WHERE v21 >= 1e9
ORDER BY yoy_growth_pct DESC
LIMIT 15;

-- ============================================================
-- @id: Q32
-- @title: Activation opportunity - big user base, low usage (2022 Q4)
-- @category: F. Districts
-- @description: Districts in the top quartile for registered users but the bottom quartile for transactions per user.
-- @insight: 7 of the top 14 are in West Bengal (South 24 Parganas, Murshidabad, Hooghly, Howrah, Nadia...), plus Gujarat and Kerala: 700k-1.8M users each, transacting only ~9 times per quarter vs 27.7 nationally.
WITH d AS (
    SELECT state, district, registered_users, txn_per_user, txn_amount,
           NTILE(4) OVER (ORDER BY registered_users DESC) AS user_q,
           NTILE(4) OVER (ORDER BY txn_per_user ASC)      AS usage_q
    FROM v_district_quarter
    WHERE period_id = 20224 AND registered_users > 0
)
SELECT district, state, registered_users, txn_per_user,
       ROUND(txn_amount / 1e7, 0) AS value_cr
FROM d
WHERE user_q = 1 AND usage_q = 1
ORDER BY registered_users DESC
LIMIT 20;

-- ============================================================
-- @id: Q33
-- @title: De-trended seasonality index by quarter
-- @category: G. Seasonality & forecast
-- @description: Classical decomposition: divide each quarter's value by a centred 4-quarter geometric moving average (the trend), average by quarter, and normalise to 100.
-- @insight: After removing the growth trend, seasonality is weak: Q4 +3.6%, Q1 +1.3%, Q3 -0.7%, Q2 -4.2% vs average. Quarter-to-quarter movement is trend, not season - a naive 'Q4 is 36% above the yearly average' reading would just be the growth curve.
WITH w AS (
    SELECT quarter, year, txn_amount,
           LN(LAG(txn_amount, 2)  OVER o) AS l_m2, LN(LAG(txn_amount, 1)  OVER o) AS l_m1, LN(txn_amount) AS l_0,
           LN(LEAD(txn_amount, 1) OVER o) AS l_p1, LN(LEAD(txn_amount, 2) OVER o) AS l_p2
    FROM v_national_quarter
    WINDOW o AS (ORDER BY period_id)
), r AS (   -- ratio of actual to a centred 2x4 geometric moving average (the trend)
    SELECT quarter, year, txn_amount / EXP((0.5 * l_m2 + l_m1 + l_0 + l_p1 + 0.5 * l_p2) / 4.0) AS ratio
    FROM w WHERE l_m2 IS NOT NULL AND l_p2 IS NOT NULL
), q AS (SELECT quarter, AVG(ratio) AS raw_idx, COUNT(*) AS n_obs FROM r GROUP BY quarter)
SELECT quarter, n_obs,
       ROUND(100 * raw_idx / (SELECT AVG(raw_idx) FROM q), 1) AS seasonal_index   -- 100 = no seasonal effect
FROM q ORDER BY quarter;

-- ============================================================
-- @id: Q34
-- @title: Pareto / ABC classification of states (2022 value)
-- @category: G. Seasonality & forecast
-- @description: Class A = states that together make the first 80% of value, B = next 15%, C = the remaining 5%.
-- @insight: 11 'A' states make 83.7% of value, 5 'B' states 11.6%, and 20 'C' states (mostly UTs and the North-East) just 4.7%.
WITH s AS (
    SELECT state, region, txn_amount,
           100.0 * SUM(txn_amount) OVER (ORDER BY txn_amount DESC) / SUM(txn_amount) OVER () AS cum_pct,
           100.0 * txn_amount / SUM(txn_amount) OVER () AS pct
    FROM v_state_year WHERE year = 2022
)
SELECT CASE WHEN cum_pct - pct < 80 THEN 'A' WHEN cum_pct - pct < 95 THEN 'B' ELSE 'C' END AS abc_class,
       COUNT(*) AS states, ROUND(SUM(pct), 1) AS pct_of_value,
       GROUP_CONCAT(state, ', ') AS members
FROM s
GROUP BY abc_class
ORDER BY abc_class;

-- ============================================================
-- @id: Q35
-- @title: Two-scenario forecast for the next 4 quarters (pure SQL)
-- @category: G. Seasonality & forecast
-- @description: Momentum case compounds the last-4-quarter average QoQ growth; trend ceiling fits ln(value) = a + b*t on the last 8 quarters by least squares and extrapolates.
-- @insight: Momentum case (+13%/qtr) projects ~Rs 30.9 lakh cr for 2023 Q4 and the trend ceiling (+17.3%/qtr) ~Rs 38.3 lakh cr, i.e. +63% to +103% vs 2022 Q4. Growth is decelerating (YoY 110% -> 63% during 2022), so the lower case is the better planning baseline. Scenario analysis only.
WITH d AS (
    SELECT period_index AS t, LN(txn_amount_cr) AS y FROM v_national_quarter WHERE period_index > 12
), m AS (
    SELECT AVG(t) AS tb, AVG(y) AS yb,
           SUM((t - (SELECT AVG(t) FROM d)) * (y - (SELECT AVG(y) FROM d))) AS sxy,
           SUM((t - (SELECT AVG(t) FROM d)) * (t - (SELECT AVG(t) FROM d))) AS sxx
    FROM d
), fit AS (SELECT sxy / sxx AS b, yb - (sxy / sxx) * tb AS a FROM m),
mom AS (   -- average QoQ growth of the last 4 quarters
    SELECT AVG(r) AS g FROM (
        SELECT period_index, txn_amount_cr / LAG(txn_amount_cr) OVER (ORDER BY period_id) - 1 AS r
        FROM v_national_quarter) WHERE period_index > 16
), last AS (SELECT txn_amount_cr AS v FROM v_national_quarter WHERE period_index = 20),
f(h, t) AS (VALUES (1, 21), (2, 22), (3, 23), (4, 24))
SELECT '2023 Q' || f.h AS period,
       ROUND(last.v * POW(1 + mom.g, f.h), 0) AS momentum_case_cr,
       ROUND(EXP(fit.a + fit.b * f.t), 0)      AS trend_ceiling_cr,
       ROUND(100 * mom.g, 1)                   AS momentum_qoq_pct,
       ROUND(100 * (EXP(fit.b) - 1), 1)        AS trend_qoq_pct
FROM fit, mom, last, f
ORDER BY f.h;

-- ============================================================
-- @id: Q36
-- @title: Detector - districts with unexplained step-changes
-- @category: A. Data quality
-- @description: Flags district-quarters where transactions jump >= 1.8x in ONE quarter while registered users grow < 25% (base >= 5M txns). Organic adoption moves users and usage together; a pure usage spike is a red flag.
-- @insight: Hyderabad (+Rs 81,000 cr) and Chhindwara (+Rs 22,000 cr) in 2022 Q3 are unmistakable: transactions x2.3 and x18.9 while users grew only 5%. Chengalpattu, Mumbai, Varanasi, Durg and Purba Bardhaman show the same 2.5-3.3x signature in the same quarter, pointing to a systemic re-attribution/reporting change rather than organic growth. These two are registered in dq_flagged_district.
WITH g AS (
    SELECT state, district, period_label, period_id, txn_count, txn_amount_cr, registered_users,
           LAG(txn_count)        OVER w AS prev_txn,
           LAG(registered_users) OVER w AS prev_users,
           LAG(txn_amount_cr)    OVER w AS prev_value_cr
    FROM v_district_quarter
    WINDOW w AS (PARTITION BY state, district ORDER BY period_id)
)
SELECT state, district, period_label,
       ROUND(txn_count * 1.0 / prev_txn, 2)          AS txn_multiple,
       ROUND(registered_users * 1.0 / prev_users, 2) AS user_multiple,
       ROUND(prev_value_cr, 0)                       AS prev_value_cr,
       ROUND(txn_amount_cr, 0)                       AS value_cr,
       ROUND(txn_amount_cr - prev_value_cr, 0)       AS value_added_cr
FROM g
WHERE prev_txn >= 5000000
  AND txn_count * 1.0 / prev_txn >= 1.8
  AND registered_users * 1.0 / prev_users < 1.25
ORDER BY value_added_cr DESC
LIMIT 12;

-- ============================================================
-- @id: Q37
-- @title: Impact of flagged districts on national growth (raw vs adjusted)
-- @category: A. Data quality
-- @description: Compares national QoQ growth computed from all data (raw) with growth computed after excluding the districts in dq_flagged_district (adjusted view).
-- @insight: Excluding the two flagged districts, 2022 Q3 value growth is +0.5% instead of +7.1%: ~94% of that quarter's apparent value increase came from just two districts. The underlying slowdown in 2022 is sharper than the raw series shows.
WITH x AS (
    SELECT r.period_id, r.period_label,
           r.txn_amount_cr AS raw_value_cr, a.txn_amount_cr AS adj_value_cr,
           100.0 * (r.txn_amount * 1.0 / LAG(r.txn_amount) OVER (ORDER BY r.period_id) - 1) AS qoq_raw,
           100.0 * (a.txn_amount * 1.0 / LAG(a.txn_amount) OVER (ORDER BY r.period_id) - 1) AS qoq_adj,
           100.0 * (r.txn_count  * 1.0 / LAG(r.txn_count)  OVER (ORDER BY r.period_id) - 1) AS cnt_raw,
           100.0 * (a.txn_count  * 1.0 / LAG(a.txn_count)  OVER (ORDER BY r.period_id) - 1) AS cnt_adj
    FROM v_national_quarter r JOIN v_national_quarter_adj a USING (period_id)
)
SELECT period_label, raw_value_cr, adj_value_cr,
       ROUND(qoq_raw, 1) AS value_qoq_raw_pct, ROUND(qoq_adj, 1) AS value_qoq_adj_pct,
       ROUND(cnt_raw, 1) AS count_qoq_raw_pct, ROUND(cnt_adj, 1) AS count_qoq_adj_pct
FROM x
WHERE period_id >= 20211
ORDER BY period_id;

-- ============================================================
-- @id: Q38
-- @title: State leaderboard 2022 - raw vs adjusted
-- @category: A. Data quality
-- @description: Re-ranks states by 2022 value after excluding flagged districts, showing who moves and how much value was removed.
-- @insight: Telangana is #1 in the raw data (14.5% of value) but #5 without Hyderabad; Maharashtra becomes #1 (13.3% of adjusted value). Madhya Pradesh stays #7 but 15.6% of its value is Chhindwara. All other states are unchanged.
WITH r AS (
    SELECT state, year, SUM(txn_amount) AS v_raw,
           RANK() OVER (PARTITION BY year ORDER BY SUM(txn_amount) DESC) AS rank_raw
    FROM v_state_quarter GROUP BY state, year
), a AS (
    SELECT state, year, SUM(txn_amount) AS v_adj,
           RANK() OVER (PARTITION BY year ORDER BY SUM(txn_amount) DESC) AS rank_adj
    FROM v_state_quarter_adj GROUP BY state, year
)
SELECT r.state, r.rank_raw, a.rank_adj, r.rank_raw - a.rank_adj AS rank_change,
       ROUND(r.v_raw / 1e7, 0) AS value_raw_cr, ROUND(a.v_adj / 1e7, 0) AS value_adj_cr,
       ABS(ROUND(100.0 * (r.v_raw - a.v_adj) / r.v_raw, 1)) AS pct_removed
FROM r JOIN a USING (state, year)
WHERE r.year = 2022 AND (r.v_raw <> a.v_adj OR r.rank_raw <= 6)
ORDER BY r.rank_raw
LIMIT 10;
