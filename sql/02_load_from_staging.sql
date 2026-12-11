-- =====================================================================
-- 02  Load the model from the staging tables (stg_*), created in Python
-- =====================================================================
INSERT INTO dim_product
SELECT TRIM(product), TRIM(flavor), TRIM(size), min_batch_time FROM stg_products;

INSERT INTO dim_operator
SELECT DISTINCT TRIM(operator) FROM stg_line ORDER BY 1;

INSERT INTO dim_factor
SELECT factor, TRIM(description), TRIM(operator_error) = 'Yes',
       CASE WHEN TRIM(operator_error) = 'Yes' THEN 'Operator error' ELSE 'Equipment and supply' END
FROM stg_factors;

INSERT INTO dim_date
SELECT d, dayname(d), strftime(d, '%a %d %b')
FROM (SELECT DISTINCT CAST(date AS DATE) AS d FROM stg_line);

INSERT INTO fact_batch
SELECT l.batch,
       CAST(l.date AS DATE),
       TRIM(l.product),
       TRIM(l.operator),
       l.start_time,
       l.end_time,
       l.end_time < l.start_time,
       CAST(date_diff('minute', l.start_time, l.end_time)
            + CASE WHEN l.end_time < l.start_time THEN 1440 ELSE 0 END AS INTEGER),
       p.min_batch_time,
       COALESCE(d.total, 0)
FROM stg_line l
JOIN stg_products p ON TRIM(p.product) = TRIM(l.product)
LEFT JOIN (SELECT batch, SUM(minutes) AS total FROM stg_downtime GROUP BY batch) d ON d.batch = l.batch;

INSERT INTO fact_downtime
SELECT batch, factor, CAST(minutes AS INTEGER) FROM stg_downtime WHERE minutes > 0;
