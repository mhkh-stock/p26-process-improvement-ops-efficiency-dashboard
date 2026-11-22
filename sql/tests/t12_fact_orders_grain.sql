-- fact_orders: one row per silver order, no NULL keys. Expect 0 rows.
SELECT order_id FROM fact_orders WHERE order_id IS NULL
   OR order_date IS NULL OR product_code IS NULL OR line_id IS NULL
UNION ALL
SELECT order_id FROM (
    SELECT order_id, COUNT(*) AS n FROM fact_orders GROUP BY order_id HAVING n > 1);
