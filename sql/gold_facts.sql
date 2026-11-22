-- P26 gold_facts: fact_orders (one row per clean order, with the
-- economics), fact_stage_times (one row per order x stage),
-- fact_defects (one row per clean defect-cause row).
--
-- Economics, stated plainly (also in README / Method sheet):
--   defect_cost_pkr = units_defective x unit cost (value of defective output)
--   rework_cost_pkr = units_rework x 40% of unit cost
--       (rework costs labour + materials to fix — 40% is the plant's
--       stated rework rate, not a market price)
--   scrap_cost_pkr  = units_scrap x 100% of unit cost (material + time lost)
--   quality_cost    = rework cost + scrap cost
INSERT INTO fact_orders
SELECT o.order_id, o.order_date, o.product_code, o.line_id,
       o.units_ordered, o.units_produced, o.units_good,
       o.units_defective, o.units_rework, o.units_scrap,
       o.units_defective * p.unit_cost_pkr,
       CAST(ROUND(o.units_rework * p.unit_cost_pkr * 0.40) AS INTEGER),
       o.units_scrap * p.unit_cost_pkr
FROM silver_orders o
JOIN dim_product p ON p.product_code = o.product_code;

INSERT INTO fact_stage_times
SELECT order_id, stage, planned_minutes, actual_minutes
FROM silver_stage_times;

INSERT INTO fact_defects
SELECT defect_id, order_id, defect_cause, units_affected
FROM silver_defects;
