-- In fact_orders: rework + scrap = defective, and quality cost =
-- rework cost + scrap cost; rework cost = 40% of unit cost x rework units.
-- Expect 0 rows.
SELECT order_id FROM fact_orders
WHERE units_rework + units_scrap <> units_defective
UNION ALL
SELECT order_id FROM fact_orders f
JOIN dim_product p ON p.product_code = f.product_code
WHERE f.rework_cost_pkr <> CAST(ROUND(f.units_rework * p.unit_cost_pkr * 0.40) AS INTEGER)
   OR f.scrap_cost_pkr <> f.units_scrap * p.unit_cost_pkr;
