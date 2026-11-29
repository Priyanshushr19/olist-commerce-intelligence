-- Olist Commerce Intelligence: DuckDB analytics
-- Monetary values are BRL. Queries are read-only against imported tables.
-- Keep order-grain calculations on fact_orders. Use fact_order_items only for item-grain attribution.

-- 1) Order status mix and cancellation rate (all statuses; same purchase cohort).
SELECT order_status, COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_all_orders
FROM fact_orders GROUP BY order_status ORDER BY orders DESC;

SELECT COUNT(*) AS all_orders,
       COUNT(*) FILTER (WHERE order_status = 'canceled') AS canceled_orders,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct
FROM fact_orders;

-- 2) Delivered-order commercial KPIs. Never join raw item rows into this aggregation.
SELECT COUNT(*) AS delivered_orders,
       SUM(total_order_value) AS gross_order_value_brl,
       SUM(total_payment_value) AS recorded_payment_value_brl,
       SUM(total_items_value) AS merchandise_value_brl,
       SUM(total_freight_value) AS freight_value_brl,
       SUM(total_order_value) / NULLIF(COUNT(*), 0) AS average_order_value_brl
FROM fact_orders WHERE order_status = 'delivered';

-- 3) Monthly delivered Gross Order Value.
SELECT DATE_TRUNC('month', CAST(order_date_id AS DATE)) AS purchase_month,
       SUM(total_order_value) AS gross_order_value_brl
FROM fact_orders WHERE order_status = 'delivered'
GROUP BY 1 ORDER BY 1;

-- 4) Period-specific repeat customers. Change the inclusive date bounds as needed.
WITH qualifying_orders AS (
    SELECT customer_unique_id, COUNT(*) AS delivered_orders
    FROM fact_orders
    WHERE order_status = 'delivered'
      AND CAST(order_date_id AS DATE) BETWEEN DATE '2016-09-04' AND DATE '2018-10-17'
    GROUP BY customer_unique_id
)
SELECT COUNT(*) AS active_customers,
       COUNT(*) FILTER (WHERE delivered_orders >= 2) AS repeat_customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE delivered_orders >= 2) / NULLIF(COUNT(*), 0), 2) AS repeat_purchase_rate_pct
FROM qualifying_orders;

-- 5) Delivery timeliness: compare calendar dates; missing actual timestamps are excluded.
SELECT COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL) AS eligible_deliveries,
       COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL
           AND CAST(order_delivered_customer_date AS DATE) <= CAST(order_estimated_delivery_date AS DATE)) AS on_time_deliveries,
       COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL
           AND CAST(order_delivered_customer_date AS DATE) > CAST(order_estimated_delivery_date AS DATE)) AS late_deliveries,
       COUNT(*) FILTER (WHERE order_delivered_customer_date IS NULL) AS missing_delivery_timestamps
FROM fact_orders WHERE order_status = 'delivered';

-- 6) Category attribution: item-grain revenue, delivered parent orders, matching lines only.
SELECT p.product_category_name_en AS category, SUM(i.item_total_value) AS attributed_item_value_brl,
       COUNT(*) AS item_lines, COUNT(DISTINCT i.order_id) AS orders_containing_category
FROM fact_order_items i
JOIN fact_orders o ON o.order_id = i.order_id
JOIN dim_products p ON p.product_id = i.product_id
WHERE o.order_status = 'delivered'
GROUP BY 1 ORDER BY attributed_item_value_brl DESC LIMIT 10;

-- 7) Seller attribution: item-grain value, not seller payout or profit.
SELECT i.seller_id, SUM(i.item_total_value) AS attributed_item_value_brl,
       COUNT(*) AS item_lines, COUNT(DISTINCT i.order_id) AS orders_containing_seller
FROM fact_order_items i JOIN fact_orders o ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY i.seller_id ORDER BY attributed_item_value_brl DESC LIMIT 10;

-- 8) First-delivered-order acquisition cohorts (counts, not retention rates).
WITH first_delivered_order AS (
    SELECT customer_unique_id, MIN(CAST(order_date_id AS DATE)) AS first_delivered_date
    FROM fact_orders WHERE order_status = 'delivered' GROUP BY customer_unique_id
)
SELECT DATE_TRUNC('month', first_delivered_date) AS first_delivery_cohort_month, COUNT(*) AS customers
FROM first_delivered_order GROUP BY 1 ORDER BY 1;

-- 9) Review average and coverage. Null scores remain missing, not zero.
SELECT AVG(review_score) AS average_review_score, COUNT(review_score) AS scored_delivered_orders,
       COUNT(*) AS delivered_orders, 100.0 * COUNT(review_score) / NULLIF(COUNT(*), 0) AS review_coverage_pct
FROM fact_orders WHERE order_status = 'delivered';
