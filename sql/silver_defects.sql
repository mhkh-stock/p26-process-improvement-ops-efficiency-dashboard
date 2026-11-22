-- P26 silver_defects: clean defect-cause rows. Guards:
--   1. order must be a clean (silver) order
--   2. units_affected > 0
--   3. the order's defect rows must sum to exactly its units_defective —
--      an order whose cause rows do not add up is rejected as a whole
--      (its cause split cannot be trusted), and the rejection is listed
--      in outputs/dq_report.md
DROP TABLE IF EXISTS silver_defects;
CREATE TABLE silver_defects AS
SELECT d.defect_id, d.order_id, d.defect_cause, d.units_affected
FROM bronze_defects d
JOIN silver_orders o ON o.order_id = d.order_id
WHERE d.units_affected > 0
  AND (
      SELECT SUM(d2.units_affected)
      FROM bronze_defects d2
      WHERE d2.order_id = d.order_id
  ) = o.units_defective;
