-- Silver stage times must hold no exact duplicate. Expect 0 rows.
SELECT order_id, stage, planned_minutes, actual_minutes, COUNT(*) AS n
FROM silver_stage_times
GROUP BY order_id, stage, planned_minutes, actual_minutes
HAVING COUNT(*) > 1;
