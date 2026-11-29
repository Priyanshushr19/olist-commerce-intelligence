-- ============================================================================
-- SCRIPT 02: DATA QUALITY & INTEGRITY AUDIT SUITE
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Purpose: Diagnostic test suite for orphan records, nulls, temporal anomalies,
--          financial outliers, and integrity violations.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- TEST 1: Table Volume & Row Count Verification
-- ----------------------------------------------------------------------------
SELECT 'customers' AS table_name, COUNT(*) AS total_rows, COUNT(DISTINCT customer_id) AS distinct_pk FROM customers
UNION ALL
SELECT 'orders', COUNT(*), COUNT(DISTINCT order_id) FROM orders
UNION ALL
SELECT 'order_items', COUNT(*), COUNT(DISTINCT order_id || '_' || order_item_id) FROM order_items
UNION ALL
SELECT 'order_payments', COUNT(*), COUNT(DISTINCT order_id || '_' || payment_sequential) FROM order_payments
UNION ALL
SELECT 'order_reviews', COUNT(*), COUNT(DISTINCT review_id || '_' || order_id) FROM order_reviews
UNION ALL
SELECT 'products', COUNT(*), COUNT(DISTINCT product_id) FROM products
UNION ALL
SELECT 'sellers', COUNT(*), COUNT(DISTINCT seller_id) FROM sellers
UNION ALL
SELECT 'product_category_translation', COUNT(*), COUNT(DISTINCT product_category_name) FROM product_category_name_translation
UNION ALL
SELECT 'geolocation', COUNT(*), COUNT(DISTINCT geolocation_zip_code_prefix) FROM geolocation;

-- ----------------------------------------------------------------------------
-- TEST 2: Primary Key Uniqueness & Duplicate Audit
-- Expected: 0 duplicate rows for all primary keys
-- ----------------------------------------------------------------------------
-- 2A. Customers PK Check
SELECT 'customers' AS table_name, customer_id, COUNT(*) AS duplicate_count
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- 2B. Orders PK Check
SELECT 'orders' AS table_name, order_id, COUNT(*) AS duplicate_count
FROM orders
GROUP BY order_id
HAVING COUNT(*) > 1;

-- 2C. Order Items Composite PK Check
SELECT 'order_items' AS table_name, order_id, order_item_id, COUNT(*) AS duplicate_count
FROM order_items
GROUP BY order_id, order_item_id
HAVING COUNT(*) > 1;

-- 2D. Order Payments Composite PK Check
SELECT 'order_payments' AS table_name, order_id, payment_sequential, COUNT(*) AS duplicate_count
FROM order_payments
GROUP BY order_id, payment_sequential
HAVING COUNT(*) > 1;

-- 2E. Order Reviews Composite PK Check
SELECT 'order_reviews' AS table_name, review_id, order_id, COUNT(*) AS duplicate_count
FROM order_reviews
GROUP BY review_id, order_id
HAVING COUNT(*) > 1;

-- ----------------------------------------------------------------------------
-- TEST 3: Referential Integrity & Orphan Record Detection
-- Expected: 0 orphan records across all parent-child relationships
-- ----------------------------------------------------------------------------
-- 3A. Orders referencing non-existent Customers
SELECT 'orders -> customers orphan' AS test_name, COUNT(*) AS orphan_count
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- 3B. Order Items referencing non-existent Orders
SELECT 'order_items -> orders orphan' AS test_name, COUNT(*) AS orphan_count
FROM order_items oi
LEFT JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_id IS NULL;

-- 3C. Order Items referencing non-existent Products
SELECT 'order_items -> products orphan' AS test_name, COUNT(*) AS orphan_count
FROM order_items oi
LEFT JOIN products p ON oi.product_id = p.product_id
WHERE p.product_id IS NULL;

-- 3D. Order Items referencing non-existent Sellers
SELECT 'order_items -> sellers orphan' AS test_name, COUNT(*) AS orphan_count
FROM order_items oi
LEFT JOIN sellers s ON oi.seller_id = s.seller_id
WHERE s.seller_id IS NULL;

-- 3E. Order Payments referencing non-existent Orders
SELECT 'order_payments -> orders orphan' AS test_name, COUNT(*) AS orphan_count
FROM order_payments op
LEFT JOIN orders o ON op.order_id = o.order_id
WHERE o.order_id IS NULL;

-- 3F. Order Reviews referencing non-existent Orders
SELECT 'order_reviews -> orders orphan' AS test_name, COUNT(*) AS orphan_count
FROM order_reviews r
LEFT JOIN orders o ON r.order_id = o.order_id
WHERE o.order_id IS NULL;

-- ----------------------------------------------------------------------------
-- TEST 4: Null Value Diagnostic on Critical Columns
-- ----------------------------------------------------------------------------
SELECT 
    'orders' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) - COUNT(order_id) AS null_order_id,
    COUNT(*) - COUNT(customer_id) AS null_customer_id,
    COUNT(*) - COUNT(order_purchase_timestamp) AS null_purchase_ts,
    COUNT(*) - COUNT(order_approved_at) AS null_approved_at,
    COUNT(*) - COUNT(order_delivered_carrier_date) AS null_carrier_date,
    COUNT(*) - COUNT(order_delivered_customer_date) AS null_customer_delivered_date,
    COUNT(*) - COUNT(order_estimated_delivery_date) AS null_estimated_delivery_date
FROM orders;

SELECT 
    'products' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) - COUNT(product_id) AS null_product_id,
    COUNT(*) - COUNT(product_category_name) AS null_category_name,
    COUNT(*) - COUNT(product_weight_g) AS null_weight
FROM products;

-- ----------------------------------------------------------------------------
-- TEST 5: Temporal Logic & Date Consistency Checks
-- ----------------------------------------------------------------------------
-- 5A. Impossible timeline: Delivery occurred BEFORE purchase timestamp
SELECT 'Delivery Before Purchase' AS anomaly_type, COUNT(*) AS anomaly_count
FROM orders
WHERE order_delivered_customer_date < order_purchase_timestamp;

-- 5B. Impossible timeline: Approval occurred BEFORE purchase timestamp
SELECT 'Approval Before Purchase' AS anomaly_type, COUNT(*) AS anomaly_count
FROM orders
WHERE order_approved_at < order_purchase_timestamp;

-- 5C. Delivered orders with NULL delivery date (Data Inconsistency)
SELECT 'Delivered Status but NULL Delivered Date' AS anomaly_type, COUNT(*) AS anomaly_count
FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL;

-- 5D. Canceled orders that have a delivery date (Status Inconsistency)
SELECT 'Canceled Status but Delivered Date Present' AS anomaly_type, COUNT(*) AS anomaly_count
FROM orders
WHERE order_status = 'canceled' AND order_delivered_customer_date IS NOT NULL;

-- ----------------------------------------------------------------------------
-- TEST 6: Financial Boundary & Sanity Checks
-- ----------------------------------------------------------------------------
-- 6A. Negative item prices or freight
SELECT 'Negative/Zero Prices' AS test_name, COUNT(*) AS count
FROM order_items
WHERE price <= 0;

SELECT 'Negative Freight Values' AS test_name, COUNT(*) AS count
FROM order_items
WHERE freight_value < 0;

-- 6B. Negative or zero payment values
SELECT 'Negative/Zero Payments' AS test_name, COUNT(*) AS count
FROM order_payments
WHERE payment_value <= 0;

-- 6C. Financial reconciliation: Total Payments vs (Total Items + Total Freight)
-- (Tolerance of 1.00 BRL to account for rounding/installments differences)
WITH order_item_totals AS (
    SELECT order_id, SUM(price + freight_value) AS calculated_order_total
    FROM order_items
    GROUP BY order_id
),
order_payment_totals AS (
    SELECT order_id, SUM(payment_value) AS recorded_payment_total
    FROM order_payments
    GROUP BY order_id
)
SELECT 
    COUNT(*) AS total_compared_orders,
    SUM(CASE WHEN ABS(p.recorded_payment_total - i.calculated_order_total) < 1.00 THEN 1 ELSE 0 END) AS matching_orders,
    SUM(CASE WHEN ABS(p.recorded_payment_total - i.calculated_order_total) >= 1.00 THEN 1 ELSE 0 END) AS mismatched_orders
FROM order_item_totals i
JOIN order_payment_totals p ON i.order_id = p.order_id;

-- ----------------------------------------------------------------------------
-- TEST 7: Category Translation Completeness
-- Expected: Identify product categories that lack English translations
-- ----------------------------------------------------------------------------
SELECT DISTINCT p.product_category_name AS untranslated_category, COUNT(*) AS product_count
FROM products p
LEFT JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name
WHERE p.product_category_name IS NOT NULL AND t.product_category_name_english IS NULL
GROUP BY p.product_category_name;

-- ----------------------------------------------------------------------------
-- TEST 8: Review Score Validation
-- Expected: All scores strictly between 1 and 5
-- ----------------------------------------------------------------------------
SELECT 'Invalid Review Scores' AS test_name, COUNT(*) AS count
FROM order_reviews
WHERE review_score < 1 OR review_score > 5 OR review_score IS NULL;
