-- Silver stage times: minutes > 0 and order must be a silver order.
-- Expect 0 rows.
SELECT order_id, stage, planned_minutes, actual_minutes
FROM silver_stage_times
WHERE planned_minutes <= 0 OR actual_minutes <= 0
   OR order_id NOT IN (SELECT order_id FROM silver_orders);
