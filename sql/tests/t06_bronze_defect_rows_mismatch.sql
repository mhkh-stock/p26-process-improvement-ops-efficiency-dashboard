-- Expect exactly 1 order whose defect-cause rows do not sum to its
-- units_defective (planted: ORD-9994, 25 + 15 = 40 vs 35 defective).
SELECT o.order_id, o.units_defective, SUM(d.units_affected) AS cause_units
FROM bronze_orders o
JOIN bronze_defects d ON d.order_id = o.order_id
GROUP BY o.order_id, o.units_defective
HAVING SUM(d.units_affected) <> o.units_defective;
