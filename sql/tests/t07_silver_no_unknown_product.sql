-- Silver must hold no order with an unknown product. Expect 0 rows.
SELECT order_id, product_code
FROM silver_orders
WHERE product_code NOT IN (SELECT product_code FROM dim_product);
