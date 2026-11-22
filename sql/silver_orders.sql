-- P26 silver_orders: clean orders. Guards (a row failing any guard is
-- rejected, never silently fixed):
--   1. product_code must exist in the product master
--   2. units_produced > 0
--   3. units_good + units_defective = units_produced
--   4. units_rework + units_scrap = units_defective
--   5. no negative counts
DROP TABLE IF EXISTS silver_orders;
CREATE TABLE silver_orders AS
SELECT *
FROM bronze_orders
WHERE product_code IN (SELECT product_code FROM bronze_products)
  AND units_produced > 0
  AND units_good >= 0
  AND units_defective >= 0
  AND units_rework >= 0
  AND units_scrap >= 0
  AND units_good + units_defective = units_produced
  AND units_rework + units_scrap = units_defective;
