-- P26 — schema: bronze landing tables + gold star-schema DDL.
-- Bronze loads the CSVs exactly as received. Gold is built by
-- sql/gold_dimensions.sql, sql/gold_facts.sql and sql/gold_marts.sql.
-- SQLite. Run via src/build_pipeline.py.

DROP TABLE IF EXISTS bronze_orders;
CREATE TABLE bronze_orders (
    order_id        TEXT,
    order_date      TEXT,
    product_code    TEXT,
    line_id         TEXT,
    units_ordered   INTEGER,
    units_produced  INTEGER,
    units_good      INTEGER,
    units_defective INTEGER,
    units_rework    INTEGER,
    units_scrap     INTEGER
);

DROP TABLE IF EXISTS bronze_stage_times;
CREATE TABLE bronze_stage_times (
    order_id        TEXT,
    stage           TEXT,
    planned_minutes INTEGER,
    actual_minutes  INTEGER
);

DROP TABLE IF EXISTS bronze_defects;
CREATE TABLE bronze_defects (
    defect_id      TEXT,
    order_id       TEXT,
    defect_cause   TEXT,
    units_affected INTEGER
);

DROP TABLE IF EXISTS bronze_products;
CREATE TABLE bronze_products (
    product_code   TEXT,
    product_name   TEXT,
    category       TEXT,
    unit_cost_pkr  INTEGER,
    unit_price_pkr INTEGER
);

-- ---- gold star schema ----
DROP TABLE IF EXISTS dim_product;
CREATE TABLE dim_product (
    product_code   TEXT PRIMARY KEY,
    product_name   TEXT NOT NULL,
    category       TEXT NOT NULL,
    unit_cost_pkr  INTEGER NOT NULL,
    unit_price_pkr INTEGER NOT NULL
);

DROP TABLE IF EXISTS dim_line;
CREATE TABLE dim_line (
    line_id   TEXT PRIMARY KEY,
    line_name TEXT NOT NULL
);

DROP TABLE IF EXISTS dim_stage;
CREATE TABLE dim_stage (
    stage            TEXT PRIMARY KEY,
    stage_order      INTEGER NOT NULL,
    planned_min_per_unit REAL NOT NULL
);

DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date (
    date_key TEXT PRIMARY KEY,
    month    TEXT NOT NULL,
    weekday  INTEGER NOT NULL
);

DROP TABLE IF EXISTS fact_orders;
CREATE TABLE fact_orders (
    order_id        TEXT PRIMARY KEY,
    order_date      TEXT NOT NULL,
    product_code    TEXT NOT NULL,
    line_id         TEXT NOT NULL,
    units_ordered   INTEGER NOT NULL,
    units_produced  INTEGER NOT NULL,
    units_good      INTEGER NOT NULL,
    units_defective INTEGER NOT NULL,
    units_rework    INTEGER NOT NULL,
    units_scrap     INTEGER NOT NULL,
    defect_cost_pkr INTEGER NOT NULL,
    rework_cost_pkr INTEGER NOT NULL,
    scrap_cost_pkr  INTEGER NOT NULL
);

DROP TABLE IF EXISTS fact_stage_times;
CREATE TABLE fact_stage_times (
    order_id        TEXT NOT NULL,
    stage           TEXT NOT NULL,
    planned_minutes INTEGER NOT NULL,
    actual_minutes  INTEGER NOT NULL,
    PRIMARY KEY (order_id, stage)
);

DROP TABLE IF EXISTS fact_defects;
CREATE TABLE fact_defects (
    defect_id      TEXT PRIMARY KEY,
    order_id       TEXT NOT NULL,
    defect_cause   TEXT NOT NULL,
    units_affected INTEGER NOT NULL
);

-- ---- gold marts ----
DROP TABLE IF EXISTS mart_cycle_time_by_stage;
CREATE TABLE mart_cycle_time_by_stage (
    stage                  TEXT PRIMARY KEY,
    orders                 INTEGER NOT NULL,
    total_planned_min      INTEGER NOT NULL,
    total_actual_min       INTEGER NOT NULL,
    total_units            INTEGER NOT NULL,
    avg_planned_min_per_unit REAL NOT NULL,
    avg_actual_min_per_unit  REAL NOT NULL,
    p90_min_per_unit       REAL NOT NULL,
    variance_pct           REAL NOT NULL,
    share_of_total_time_pct REAL NOT NULL
);

DROP TABLE IF EXISTS mart_throughput_by_month;
CREATE TABLE mart_throughput_by_month (
    month          TEXT PRIMARY KEY,
    work_days      INTEGER NOT NULL,
    orders         INTEGER NOT NULL,
    units_produced INTEGER NOT NULL,
    units_good     INTEGER NOT NULL,
    units_per_day  REAL NOT NULL,
    orders_per_day REAL NOT NULL
);

DROP TABLE IF EXISTS mart_defect_by_line;
CREATE TABLE mart_defect_by_line (
    line_id          TEXT PRIMARY KEY,
    orders           INTEGER NOT NULL,
    units_produced   INTEGER NOT NULL,
    units_defective  INTEGER NOT NULL,
    defect_rate      REAL NOT NULL,
    defect_cost_pkr  INTEGER NOT NULL,
    rework_units     INTEGER NOT NULL,
    rework_cost_pkr  INTEGER NOT NULL,
    scrap_units      INTEGER NOT NULL,
    scrap_cost_pkr   INTEGER NOT NULL,
    quality_cost_pkr INTEGER NOT NULL
);

DROP TABLE IF EXISTS mart_defect_by_product;
CREATE TABLE mart_defect_by_product (
    product_code     TEXT PRIMARY KEY,
    product_name     TEXT NOT NULL,
    orders           INTEGER NOT NULL,
    units_produced   INTEGER NOT NULL,
    units_defective  INTEGER NOT NULL,
    defect_rate      REAL NOT NULL,
    defect_cost_pkr  INTEGER NOT NULL,
    rework_units     INTEGER NOT NULL,
    rework_cost_pkr  INTEGER NOT NULL,
    scrap_units      INTEGER NOT NULL,
    scrap_cost_pkr   INTEGER NOT NULL,
    quality_cost_pkr INTEGER NOT NULL
);

DROP TABLE IF EXISTS mart_defect_by_cause;
CREATE TABLE mart_defect_by_cause (
    defect_cause   TEXT PRIMARY KEY,
    defect_rows    INTEGER NOT NULL,
    units_affected INTEGER NOT NULL,
    share_pct      REAL NOT NULL,
    cost_pkr       INTEGER NOT NULL
);

DROP TABLE IF EXISTS mart_quality_cost_by_month;
CREATE TABLE mart_quality_cost_by_month (
    month              TEXT PRIMARY KEY,
    defective_units    INTEGER NOT NULL,
    defect_cost_pkr    INTEGER NOT NULL,
    rework_units       INTEGER NOT NULL,
    rework_cost_pkr    INTEGER NOT NULL,
    scrap_units        INTEGER NOT NULL,
    scrap_cost_pkr     INTEGER NOT NULL,
    quality_cost_pkr   INTEGER NOT NULL
);
