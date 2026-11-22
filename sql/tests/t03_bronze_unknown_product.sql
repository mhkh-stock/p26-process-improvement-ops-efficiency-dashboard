-- Expect exactly 1 order with an unknown product code (planted: PKG-99).
SELECT order_id, order_date, product_code
FROM bronze_orders
WHERE product_code NOT IN (SELECT product_code FROM bronze_products);
