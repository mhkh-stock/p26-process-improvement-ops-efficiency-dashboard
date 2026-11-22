-- Every silver order's defect rows must sum to its units_defective.
-- One order is the documented exception: ORD-9994's cause rows add to
-- 40 units against 35 defective, so the silver layer rejected its cause
-- rows as a whole (see outputs/dq_report.md). Expect exactly 1 row.
SELECT o.order_id, o.units_defective,
       COALESCE(SUM(d.units_affected), 0) AS cause_units
FROM silver_orders o
LEFT JOIN silver_defects d ON d.order_id = o.order_id
WHERE o.units_defective > 0
GROUP BY o.order_id, o.units_defective
HAVING SUM(d.units_affected) <> o.units_defective
    OR SUM(d.units_affected) IS NULL;
