-- P26 gold_dimensions: dim_product (from the product master),
-- dim_line (3 lines), dim_stage (4 stages, planned minutes per unit),
-- dim_date (every day Jan-Jun 2026).
INSERT INTO dim_product
SELECT product_code, product_name, category, unit_cost_pkr, unit_price_pkr
FROM bronze_products;

INSERT INTO dim_line VALUES
    ('LINE-A', 'Line A — main line'),
    ('LINE-B', 'Line B — older machines'),
    ('LINE-C', 'Line C — new line');

INSERT INTO dim_stage VALUES
    ('Cutting', 1, 0.9),
    ('Printing', 2, 2.4),
    ('Packing', 3, 1.2),
    ('Dispatch', 4, 0.6);

-- dim_date is filled by src/build_pipeline.py (one row per day, 181 days).
