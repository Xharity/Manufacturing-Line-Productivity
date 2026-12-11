-- =====================================================================
-- 03  Analysis views, one per question
-- =====================================================================

-- Q1  How efficient was the line overall?
CREATE OR REPLACE VIEW v_overall AS
SELECT COUNT(*)                                        AS batches,
       SUM(batch_minutes)                              AS total_minutes,
       SUM(min_batch_minutes)                          AS minimum_minutes,
       SUM(downtime_minutes)                           AS downtime_minutes,
       ROUND(SUM(min_batch_minutes) / SUM(batch_minutes), 4) AS line_efficiency,
       COUNT(*) FILTER (WHERE downtime_minutes = 0)    AS batches_without_downtime
FROM fact_batch;

-- Q2  Which causes lost the most time, and how much was operator error?
CREATE OR REPLACE VIEW v_factor_downtime AS
WITH t AS (
    SELECT f.factor, f.operator_error, f.cause_group, SUM(d.minutes) AS minutes, COUNT(*) AS occurrences
    FROM fact_downtime d JOIN dim_factor f USING (factor_id)
    GROUP BY ALL
)
SELECT *,
       ROUND(minutes / SUM(minutes) OVER (), 4)                                     AS share_of_downtime,
       ROUND(SUM(minutes) OVER (ORDER BY minutes DESC, factor) / SUM(minutes) OVER (), 4) AS cumulative_share,
       RANK() OVER (ORDER BY minutes DESC)                                          AS rank
FROM t;

CREATE OR REPLACE VIEW v_cause_group AS
SELECT cause_group, SUM(minutes) AS minutes, ROUND(SUM(minutes) / SUM(SUM(minutes)) OVER (), 4) AS share
FROM v_factor_downtime GROUP BY cause_group;

-- Q3  How did each operator perform?
CREATE OR REPLACE VIEW v_operator AS
SELECT b.operator,
       COUNT(*)                                             AS batches,
       SUM(b.batch_minutes)                                 AS total_minutes,
       SUM(b.downtime_minutes)                              AS downtime_minutes,
       ROUND(SUM(b.min_batch_minutes) / SUM(b.batch_minutes), 4) AS efficiency,
       ROUND(SUM(b.downtime_minutes) / COUNT(*), 1)         AS downtime_per_batch,
       COALESCE(SUM(oe.minutes), 0)                         AS operator_error_minutes,
       RANK() OVER (ORDER BY SUM(b.min_batch_minutes) / SUM(b.batch_minutes) DESC) AS rank
FROM fact_batch b
LEFT JOIN (SELECT d.batch_id, SUM(d.minutes) AS minutes
           FROM fact_downtime d JOIN dim_factor f USING (factor_id)
           WHERE f.operator_error GROUP BY d.batch_id) oe USING (batch_id)
GROUP BY b.operator;

-- Q4  Operator error by operator and cause
CREATE OR REPLACE VIEW v_operator_error_matrix AS
SELECT b.operator, f.factor, SUM(d.minutes) AS minutes
FROM fact_downtime d
JOIN dim_factor f USING (factor_id)
JOIN fact_batch b USING (batch_id)
WHERE f.operator_error
GROUP BY ALL;

-- Q5  Product and day
CREATE OR REPLACE VIEW v_product AS
SELECT p.product_code, p.flavour, p.size, COUNT(*) AS batches,
       SUM(b.batch_minutes) AS total_minutes, SUM(b.downtime_minutes) AS downtime_minutes,
       ROUND(SUM(b.min_batch_minutes) / SUM(b.batch_minutes), 4) AS efficiency
FROM fact_batch b JOIN dim_product p USING (product_code)
GROUP BY ALL;

CREATE OR REPLACE VIEW v_day AS
SELECT date_key, COUNT(*) AS batches, SUM(downtime_minutes) AS downtime_minutes,
       ROUND(SUM(min_batch_minutes) / SUM(batch_minutes), 4) AS efficiency
FROM fact_batch GROUP BY date_key;
