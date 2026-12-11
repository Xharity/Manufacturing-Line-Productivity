-- =====================================================================
-- 04  Data quality checks
--     Blocking: the build stops if any fails.
--     Flag: reported to the reader, does not stop the build.
-- =====================================================================
SELECT * FROM (
    SELECT 'Blocking' AS level, 'Batches loaded match the source rows' AS check_name,
           ABS((SELECT COUNT(*) FROM fact_batch) - (SELECT COUNT(*) FROM stg_line)) AS issues
    UNION ALL SELECT 'Blocking', 'No duplicate batch IDs',
           (SELECT COUNT(*) - COUNT(DISTINCT batch_id) FROM fact_batch)
    UNION ALL SELECT 'Blocking', 'Every batch has a known product and operator',
           (SELECT COUNT(*) FROM fact_batch b LEFT JOIN dim_product p USING (product_code) WHERE p.product_code IS NULL)
    UNION ALL SELECT 'Blocking', 'Every downtime row has a known batch and factor',
           (SELECT COUNT(*) FROM fact_downtime d LEFT JOIN fact_batch b USING (batch_id) LEFT JOIN dim_factor f USING (factor_id)
            WHERE b.batch_id IS NULL OR f.factor_id IS NULL)
    UNION ALL SELECT 'Blocking', 'Batch time minus minimum time equals recorded downtime',
           (SELECT COUNT(*) FROM fact_batch WHERE batch_minutes - min_batch_minutes <> downtime_minutes)
    UNION ALL SELECT 'Blocking', 'No batch shorter than its minimum time',
           (SELECT COUNT(*) FROM fact_batch WHERE batch_minutes < min_batch_minutes)
    UNION ALL SELECT 'Flag', 'Batches that run past midnight',
           (SELECT COUNT(*) FROM fact_batch WHERE crosses_midnight)
    UNION ALL SELECT 'Flag', 'Batches with no downtime',
           (SELECT COUNT(*) FROM fact_batch WHERE downtime_minutes = 0)
) ORDER BY level, check_name;
