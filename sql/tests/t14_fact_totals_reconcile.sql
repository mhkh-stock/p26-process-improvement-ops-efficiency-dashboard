-- Fact totals must equal silver totals, and defect cost must equal
-- defective units x unit cost. Expect 0 rows.
SELECT 'units' AS what, fact_total, silver_total FROM (
    SELECT (SELECT SUM(units_produced) FROM fact_orders) AS fact_total,
           (SELECT SUM(units_produced) FROM silver_orders) AS silver_total)
WHERE fact_total <> silver_total
UNION ALL
SELECT 'defect_cost', fact_total, silver_total FROM (
    SELECT (SELECT SUM(defect_cost_pkr) FROM fact_orders) AS fact_total,
           (SELECT SUM(o.units_defective * p.unit_cost_pkr)
            FROM silver_orders o JOIN dim_product p
            ON p.product_code = o.product_code) AS silver_total)
WHERE fact_total <> silver_total;
