-- P26 gold_marts: six marts the dashboard reads.
-- p90_min_per_unit in mart_cycle_time_by_stage is filled by
-- src/build_pipeline.py (SQLite has no percentile function).
INSERT INTO mart_cycle_time_by_stage
SELECT s.stage,
       COUNT(*) AS orders,
       SUM(s.planned_minutes) AS total_planned_min,
       SUM(s.actual_minutes) AS total_actual_min,
       SUM(o.units_produced) AS total_units,
       1.0 * SUM(s.planned_minutes) / SUM(o.units_produced) AS avg_planned_min_per_unit,
       1.0 * SUM(s.actual_minutes) / SUM(o.units_produced) AS avg_actual_min_per_unit,
       0.0 AS p90_min_per_unit,
       100.0 * (1.0 * SUM(s.actual_minutes) / SUM(s.planned_minutes) - 1.0) AS variance_pct,
       100.0 * SUM(s.actual_minutes) / (SELECT SUM(actual_minutes) FROM fact_stage_times) AS share_of_total_time_pct
FROM fact_stage_times s
JOIN fact_orders o ON o.order_id = s.order_id
GROUP BY s.stage;

INSERT INTO mart_throughput_by_month
SELECT substr(o.order_date, 1, 7) AS month,
       COUNT(DISTINCT o.order_date) AS work_days,
       COUNT(*) AS orders,
       SUM(o.units_produced) AS units_produced,
       SUM(o.units_good) AS units_good,
       1.0 * SUM(o.units_produced) / COUNT(DISTINCT o.order_date) AS units_per_day,
       1.0 * COUNT(*) / COUNT(DISTINCT o.order_date) AS orders_per_day
FROM fact_orders o
GROUP BY substr(o.order_date, 1, 7);

INSERT INTO mart_defect_by_line
SELECT o.line_id,
       COUNT(*) AS orders,
       SUM(o.units_produced) AS units_produced,
       SUM(o.units_defective) AS units_defective,
       100.0 * SUM(o.units_defective) / SUM(o.units_produced) AS defect_rate,
       SUM(o.defect_cost_pkr) AS defect_cost_pkr,
       SUM(o.units_rework) AS rework_units,
       SUM(o.rework_cost_pkr) AS rework_cost_pkr,
       SUM(o.units_scrap) AS scrap_units,
       SUM(o.scrap_cost_pkr) AS scrap_cost_pkr,
       SUM(o.rework_cost_pkr) + SUM(o.scrap_cost_pkr) AS quality_cost_pkr
FROM fact_orders o
GROUP BY o.line_id;

INSERT INTO mart_defect_by_product
SELECT o.product_code,
       p.product_name,
       COUNT(*) AS orders,
       SUM(o.units_produced) AS units_produced,
       SUM(o.units_defective) AS units_defective,
       100.0 * SUM(o.units_defective) / SUM(o.units_produced) AS defect_rate,
       SUM(o.defect_cost_pkr) AS defect_cost_pkr,
       SUM(o.units_rework) AS rework_units,
       SUM(o.rework_cost_pkr) AS rework_cost_pkr,
       SUM(o.units_scrap) AS scrap_units,
       SUM(o.scrap_cost_pkr) AS scrap_cost_pkr,
       SUM(o.rework_cost_pkr) + SUM(o.scrap_cost_pkr) AS quality_cost_pkr
FROM fact_orders o
JOIN dim_product p ON p.product_code = o.product_code
GROUP BY o.product_code, p.product_name;

INSERT INTO mart_defect_by_cause
SELECT d.defect_cause,
       COUNT(*) AS defect_rows,
       SUM(d.units_affected) AS units_affected,
       100.0 * SUM(d.units_affected) / (SELECT SUM(units_affected) FROM fact_defects) AS share_pct,
       SUM(d.units_affected * p.unit_cost_pkr) AS cost_pkr
FROM fact_defects d
JOIN fact_orders o ON o.order_id = d.order_id
JOIN dim_product p ON p.product_code = o.product_code
GROUP BY d.defect_cause;

INSERT INTO mart_quality_cost_by_month
SELECT substr(o.order_date, 1, 7) AS month,
       SUM(o.units_defective) AS defective_units,
       SUM(o.defect_cost_pkr) AS defect_cost_pkr,
       SUM(o.units_rework) AS rework_units,
       SUM(o.rework_cost_pkr) AS rework_cost_pkr,
       SUM(o.units_scrap) AS scrap_units,
       SUM(o.scrap_cost_pkr) AS scrap_cost_pkr,
       SUM(o.rework_cost_pkr) + SUM(o.scrap_cost_pkr) AS quality_cost_pkr
FROM fact_orders o
GROUP BY substr(o.order_date, 1, 7);
