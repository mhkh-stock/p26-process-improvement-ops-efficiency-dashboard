-- P26 gold_dimensions: dim_product (from the product master),
-- dim_line and dim_stage derived from the silver data itself (so a
-- real client's lines/stages appear without editing this file),
-- dim_date (every day of the order months, filled by
-- src/build_pipeline.py).
INSERT INTO dim_product
SELECT product_code, product_name, category, unit_cost_pkr, unit_price_pkr
FROM bronze_products;

INSERT INTO dim_line
SELECT DISTINCT line_id, line_id
FROM silver_orders;

-- stage_order = order stages first appear in the stage file;
-- planned_min_per_unit = planned minutes / units produced, averaged
-- over the clean orders (the same rate the cycle-time mart reports).
INSERT INTO dim_stage
SELECT s.stage,
       ROW_NUMBER() OVER (ORDER BY MIN(s.rowid)),
       1.0 * SUM(s.planned_minutes) / SUM(o.units_produced)
FROM silver_stage_times s
JOIN silver_orders o ON o.order_id = s.order_id
GROUP BY s.stage;

-- dim_date is filled by src/build_pipeline.py (one row per day).
