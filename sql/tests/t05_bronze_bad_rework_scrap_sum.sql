-- Expect exactly 1 order where rework + scrap != defective (planted).
SELECT order_id, units_defective, units_rework, units_scrap
FROM bronze_orders
WHERE units_rework + units_scrap <> units_defective;
