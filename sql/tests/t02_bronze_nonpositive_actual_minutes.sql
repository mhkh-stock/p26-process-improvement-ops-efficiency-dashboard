-- Expect exactly 2 stage rows with actual_minutes <= 0 (planted).
SELECT order_id, stage, planned_minutes, actual_minutes
FROM bronze_stage_times
WHERE actual_minutes <= 0 OR planned_minutes <= 0;
