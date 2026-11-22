-- Expect exactly 1 order where good + defective != produced (planted).
SELECT order_id, units_produced, units_good, units_defective
FROM bronze_orders
WHERE units_good + units_defective <> units_produced;
