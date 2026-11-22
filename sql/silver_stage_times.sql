-- P26 silver_stage_times: clean stage timings. Guards:
--   1. exact duplicate rows removed (keep the first occurrence)
--   2. planned_minutes > 0 and actual_minutes > 0
--   3. order must be a clean (silver) order
DROP TABLE IF EXISTS silver_stage_times;
CREATE TABLE silver_stage_times AS
SELECT order_id, stage, planned_minutes, actual_minutes
FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY order_id, stage, planned_minutes, actual_minutes
        ORDER BY rowid) AS rn
    FROM bronze_stage_times
)
WHERE rn = 1
  AND planned_minutes > 0
  AND actual_minutes > 0
  AND order_id IN (SELECT order_id FROM silver_orders);
