-- dim_date must cover all 181 days Jan-Jun 2026 with no gaps, and every
-- fact order date must exist in it. Expect 0 rows.
SELECT 'count' AS what, COUNT(*) AS n FROM dim_date HAVING n <> 181
UNION ALL
SELECT 'distinct', COUNT(DISTINCT date_key) FROM dim_date
HAVING COUNT(DISTINCT date_key) <> 181
UNION ALL
SELECT 'span', CAST(julianday(MAX(date_key)) - julianday(MIN(date_key)) AS INTEGER)
FROM dim_date
HAVING CAST(julianday(MAX(date_key)) - julianday(MIN(date_key)) AS INTEGER) <> 180
UNION ALL
SELECT 'order_date_missing', COUNT(*) FROM fact_orders
WHERE order_date NOT IN (SELECT date_key FROM dim_date)
HAVING COUNT(*) > 0;
