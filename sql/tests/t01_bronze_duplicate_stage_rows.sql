-- Expect exactly 2 duplicate stage rows in bronze (planted).
SELECT order_id, stage, planned_minutes, actual_minutes, COUNT(*) - 1 AS extra_copies
FROM bronze_stage_times
GROUP BY order_id, stage, planned_minutes, actual_minutes
HAVING COUNT(*) > 1;
