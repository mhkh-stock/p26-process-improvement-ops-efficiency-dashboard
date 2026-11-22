-- Every fact order must have exactly 4 stage rows (one per stage).
-- Expect 0 rows.
SELECT o.order_id, COUNT(s.stage) AS stages
FROM fact_orders o
LEFT JOIN fact_stage_times s ON s.order_id = o.order_id
GROUP BY o.order_id
HAVING COUNT(s.stage) <> 4;
