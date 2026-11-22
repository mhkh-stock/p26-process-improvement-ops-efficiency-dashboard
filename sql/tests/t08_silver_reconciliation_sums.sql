-- Silver orders must pass both reconciliation sums. Expect 0 rows.
SELECT order_id
FROM silver_orders
WHERE units_good + units_defective <> units_produced
   OR units_rework + units_scrap <> units_defective
   OR units_produced <= 0;
