-- ============================================================================
-- SCRIPT 05: CORE BUSINESS INTELLIGENCE & SQL ANALYTICS
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Queries: 14 High-Impact Business Analysis Queries
-- ============================================================================

-- ============================================================================
-- QUERY 1: Monthly and Yearly Revenue Trends
-- Business Question: How has revenue, order volume, and active customer count 
-- evolved month-over-month? Is the platform growing stably or experiencing seasonality?
-- ============================================================================
SELECT 
    d.year,
    d.month,
    d.year_month,
    COUNT(DISTINCT fo.order_id) AS total_orders,
    COUNT(DISTINCT fo.customer_unique_id) AS unique_customers,
    ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS gross_revenue_brl,
    ROUND(SUM(fo.total_items_value)::NUMERIC, 2) AS net_merchandise_value_brl,
    ROUND(SUM(fo.total_freight_value)::NUMERIC, 2) AS total_freight_brl,
    ROUND(AVG(fo.total_order_value)::NUMERIC, 2) AS average_order_value_brl
FROM fact_orders fo
JOIN dim_dates d ON fo.order_date_id = d.date_id
WHERE fo.order_status = 'delivered'
GROUP BY d.year, d.month, d.year_month
ORDER BY d.year, d.month;

-- ============================================================================
-- QUERY 2: Average Order Value (AOV) and Basket Size Breakdown
-- Business Question: What is the overall Average Order Value (AOV), average item price, 
-- and average items per order across delivered orders?
-- ============================================================================
SELECT 
    COUNT(DISTINCT order_id) AS total_delivered_orders,
    ROUND(SUM(total_order_value)::NUMERIC, 2) AS total_realized_revenue,
    ROUND(AVG(total_order_value)::NUMERIC, 2) AS overall_aov,
    ROUND(AVG(total_items_value)::NUMERIC, 2) AS avg_item_spend_per_order,
    ROUND(AVG(total_freight_value)::NUMERIC, 2) AS avg_freight_per_order,
    ROUND(AVG(items_count)::NUMERIC, 2) AS avg_items_per_basket,
    ROUND((SUM(total_freight_value) / NULLIF(SUM(total_order_value), 0) * 100)::NUMERIC, 2) AS freight_share_percentage
FROM fact_orders
WHERE order_status = 'delivered';

-- ============================================================================
-- QUERY 3: Top 10 Product Categories by Revenue and Margin Contribution
-- Business Question: Which product categories generate the lion's share of revenue, 
-- and what is their average item price and freight burden?
-- ============================================================================
SELECT 
    p.product_category_name_en AS category,
    COUNT(DISTINCT foi.order_id) AS total_orders,
    COUNT(foi.order_item_id) AS total_units_sold,
    ROUND(SUM(foi.item_price)::NUMERIC, 2) AS total_item_revenue_brl,
    ROUND(SUM(foi.item_freight)::NUMERIC, 2) AS total_freight_brl,
    ROUND(SUM(foi.item_total_value)::NUMERIC, 2) AS total_gross_value_brl,
    ROUND(AVG(foi.item_price)::NUMERIC, 2) AS avg_item_price_brl,
    ROUND((SUM(foi.item_price) / SUM(SUM(foi.item_price)) OVER () * 100)::NUMERIC, 2) AS revenue_share_pct
FROM fact_order_items foi
JOIN dim_products p ON foi.product_id = p.product_id
WHERE foi.order_status = 'delivered'
GROUP BY p.product_category_name_en
ORDER BY total_item_revenue_brl DESC
LIMIT 10;

-- ============================================================================
-- QUERY 4: Top 10 Sellers by Realized Sales Volume
-- Business Question: Who are our highest-performing merchants, where are they located, 
-- and what is their share of total platform revenue?
-- ============================================================================
SELECT 
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT foi.order_id) AS total_orders_fulfilled,
    COUNT(foi.order_item_id) AS total_units_sold,
    ROUND(SUM(foi.item_price)::NUMERIC, 2) AS total_merchandise_revenue_brl,
    ROUND(AVG(foi.item_price)::NUMERIC, 2) AS avg_item_price_brl,
    DENSE_RANK() OVER (ORDER BY SUM(foi.item_price) DESC) AS revenue_rank
FROM fact_order_items foi
JOIN dim_sellers s ON foi.seller_id = s.seller_id
WHERE foi.order_status = 'delivered'
GROUP BY s.seller_id, s.seller_city, s.seller_state
ORDER BY total_merchandise_revenue_brl DESC
LIMIT 10;

-- ============================================================================
-- QUERY 5: Top 10 Individual Best-Selling Products (SKUs)
-- Business Question: What individual product SKUs generate the highest revenue, 
-- and what categories do they belong to?
-- ============================================================================
SELECT 
    foi.product_id,
    p.product_category_name_en AS category,
    COUNT(foi.order_item_id) AS units_sold,
    COUNT(DISTINCT foi.order_id) AS distinct_orders,
    ROUND(SUM(foi.item_price)::NUMERIC, 2) AS total_sku_revenue_brl,
    ROUND(AVG(foi.item_price)::NUMERIC, 2) AS unit_price_brl,
    DENSE_RANK() OVER (ORDER BY SUM(foi.item_price) DESC) AS sku_rank
FROM fact_order_items foi
JOIN dim_products p ON foi.product_id = p.product_id
WHERE foi.order_status = 'delivered'
GROUP BY foi.product_id, p.product_category_name_en
ORDER BY total_sku_revenue_brl DESC
LIMIT 10;

-- ============================================================================
-- QUERY 6: Payment Method Breakdown and Average Transaction Value
-- Business Question: How do customers prefer to pay, and how does average spend 
-- vary across payment instruments?
-- ============================================================================
SELECT 
    payment_type,
    COUNT(DISTINCT order_id) AS transaction_count,
    ROUND(SUM(payment_value)::NUMERIC, 2) AS total_payment_value_brl,
    ROUND(AVG(payment_value)::NUMERIC, 2) AS avg_payment_value_brl,
    ROUND(AVG(payment_installments)::NUMERIC, 1) AS avg_installments,
    ROUND((SUM(payment_value) / SUM(SUM(payment_value)) OVER () * 100)::NUMERIC, 2) AS payment_value_share_pct
FROM order_payments
GROUP BY payment_type
ORDER BY total_payment_value_brl DESC;

-- ============================================================================
-- QUERY 7: Customer Geographic Distribution by State
-- Business Question: What are the primary geographic markets in Brazil by revenue, 
-- order density, and customer concentration?
-- ============================================================================
SELECT 
    c.customer_state,
    COUNT(DISTINCT fo.order_id) AS total_orders,
    COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
    ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS total_state_revenue_brl,
    ROUND(AVG(fo.total_order_value)::NUMERIC, 2) AS avg_order_value_brl,
    ROUND((SUM(fo.total_order_value) / SUM(SUM(fo.total_order_value)) OVER () * 100)::NUMERIC, 2) AS revenue_share_pct,
    DENSE_RANK() OVER (ORDER BY SUM(fo.total_order_value) DESC) AS state_rank
FROM fact_orders fo
JOIN dim_customers c ON fo.customer_unique_id = c.customer_unique_id
WHERE fo.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY total_state_revenue_brl DESC;

-- ============================================================================
-- QUERY 8: Top 10 Consumer Cities by Order Volume and Spend
-- Business Question: Which metropolitan cities represent the highest commercial density?
-- ============================================================================
SELECT 
    c.customer_city,
    c.customer_state,
    COUNT(DISTINCT fo.order_id) AS total_orders,
    COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
    ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS total_city_revenue_brl,
    ROUND(AVG(fo.total_order_value)::NUMERIC, 2) AS avg_city_aov_brl
FROM fact_orders fo
JOIN dim_customers c ON fo.customer_unique_id = c.customer_unique_id
WHERE fo.order_status = 'delivered'
GROUP BY c.customer_city, c.customer_state
ORDER BY total_city_revenue_brl DESC
LIMIT 10;

-- ============================================================================
-- QUERY 9: Delivery Lead Times and SLA Performance by Destination State
-- Business Question: What is the average delivery duration across Brazilian states, 
-- and which regions suffer the highest delivery delay percentages?
-- ============================================================================
SELECT 
    c.customer_state,
    COUNT(fo.order_id) AS total_delivered_orders,
    ROUND(AVG(fo.delivery_duration_days)::NUMERIC, 1) AS avg_delivery_days,
    ROUND(AVG(fo.estimated_duration_days)::NUMERIC, 1) AS avg_estimated_days,
    SUM(fo.is_delayed) AS delayed_orders_count,
    ROUND((SUM(fo.is_delayed)::NUMERIC / COUNT(fo.order_id) * 100), 2) AS delay_percentage,
    ROUND(AVG(CASE WHEN fo.is_delayed = 1 THEN fo.delay_days ELSE NULL END)::NUMERIC, 1) AS avg_days_overdue
FROM fact_orders fo
JOIN dim_customers c ON fo.customer_unique_id = c.customer_unique_id
WHERE fo.order_status = 'delivered' AND fo.delivery_duration_days IS NOT NULL
GROUP BY c.customer_state
HAVING COUNT(fo.order_id) >= 100
ORDER BY delay_percentage DESC;

-- ============================================================================
-- QUERY 10: Overall Logistics Milestone & Lead Time Breakdown
-- Business Question: Where does delivery friction occur—between checkout and carrier dispatch, 
-- or during long-haul transit by the carrier?
-- ============================================================================
SELECT 
    COUNT(order_id) AS total_delivered_orders,
    ROUND(AVG(dispatch_lead_time_days)::NUMERIC, 2) AS avg_dispatch_to_carrier_days,
    ROUND(AVG(delivery_duration_days - dispatch_lead_time_days)::NUMERIC, 2) AS avg_carrier_transit_days,
    ROUND(AVG(delivery_duration_days)::NUMERIC, 2) AS avg_total_delivery_days,
    ROUND(AVG(estimated_duration_days)::NUMERIC, 2) AS avg_promised_sla_days,
    ROUND((AVG(delivery_duration_days) / NULLIF(AVG(estimated_duration_days), 0) * 100)::NUMERIC, 1) AS actual_vs_promised_lead_time_ratio,
    SUM(is_delayed) AS total_late_orders,
    ROUND((SUM(is_delayed)::NUMERIC / COUNT(order_id) * 100), 2) AS overall_late_delivery_rate_pct
FROM fact_orders
WHERE order_status = 'delivered' 
  AND delivery_duration_days IS NOT NULL 
  AND dispatch_lead_time_days IS NOT NULL;

-- ============================================================================
-- QUERY 11: Seller Quality & Fulfillment Speed Benchmarking
-- Business Question: Which active sellers (at least 50 orders) have the fastest vs 
-- slowest dispatch lead times?
-- ============================================================================
WITH seller_fulfillment AS (
    SELECT 
        s.seller_id,
        s.seller_state,
        COUNT(DISTINCT fo.order_id) AS fulfilled_orders,
        ROUND(AVG(fo.dispatch_lead_time_days)::NUMERIC, 1) AS avg_dispatch_days,
        ROUND(AVG(fo.review_score)::NUMERIC, 2) AS avg_seller_review_score,
        ROUND((SUM(fo.is_delayed)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS seller_delay_rate_pct
    FROM fact_orders fo
    JOIN fact_order_items foi ON fo.order_id = foi.order_id
    JOIN dim_sellers s ON foi.seller_id = s.seller_id
    WHERE fo.order_status = 'delivered' AND fo.dispatch_lead_time_days IS NOT NULL
    GROUP BY s.seller_id, s.seller_state
    HAVING COUNT(DISTINCT fo.order_id) >= 50
)
SELECT 
    seller_id,
    seller_state,
    fulfilled_orders,
    avg_dispatch_days,
    avg_seller_review_score,
    seller_delay_rate_pct,
    DENSE_RANK() OVER (ORDER BY avg_dispatch_days ASC) AS speed_rank
FROM seller_fulfillment
ORDER BY avg_dispatch_days ASC
LIMIT 10;

-- ============================================================================
-- QUERY 12: Customer Satisfaction Breakdown (Review Score Distribution)
-- Business Question: What is the customer satisfaction distribution, and how frequently 
-- do dissatisfied customers leave explanatory text reviews?
-- ============================================================================
SELECT 
    review_score,
    COUNT(order_id) AS total_reviews,
    ROUND((COUNT(order_id)::NUMERIC / SUM(COUNT(order_id)) OVER () * 100), 2) AS percentage_of_total_reviews,
    SUM(has_review_comment) AS reviews_with_text_comment,
    ROUND((SUM(has_review_comment)::NUMERIC / COUNT(order_id) * 100), 2) AS comment_submission_rate_pct,
    ROUND(AVG(total_order_value)::NUMERIC, 2) AS avg_order_value_brl,
    ROUND(AVG(delivery_duration_days)::NUMERIC, 1) AS avg_delivery_days,
    ROUND((SUM(is_delayed)::NUMERIC / COUNT(order_id) * 100), 2) AS delayed_orders_pct
FROM fact_orders
WHERE review_score IS NOT NULL
GROUP BY review_score
ORDER BY review_score DESC;

-- ============================================================================
-- QUERY 13: Order Cancellation & Unfulfilled Order Rate Over Time
-- Business Question: What proportion of orders fail to complete, and has the cancellation 
-- rate changed over time?
-- ============================================================================
SELECT 
    d.year_month,
    COUNT(fo.order_id) AS total_orders_placed,
    SUM(CASE WHEN fo.order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN fo.order_status = 'canceled' THEN 1 ELSE 0 END) AS canceled_orders,
    SUM(CASE WHEN fo.order_status = 'unavailable' THEN 1 ELSE 0 END) AS unavailable_orders,
    ROUND((SUM(CASE WHEN fo.order_status IN ('canceled', 'unavailable') THEN 1 ELSE 0 END)::NUMERIC 
        / COUNT(fo.order_id) * 100), 2) AS unfulfilled_rate_pct
FROM fact_orders fo
JOIN dim_dates d ON fo.order_date_id = d.date_id
GROUP BY d.year_month
ORDER BY d.year_month;

-- ============================================================================
-- QUERY 14: Payment Installment Patterns and Basket Size Sensitivity
-- Business Question: Does allowing higher installment plans correlate with higher order values?
-- ============================================================================
SELECT 
    payment_installments,
    COUNT(DISTINCT order_id) AS order_count,
    ROUND((COUNT(DISTINCT order_id)::NUMERIC / SUM(COUNT(DISTINCT order_id)) OVER () * 100), 2) AS order_share_pct,
    ROUND(SUM(total_order_value)::NUMERIC, 2) AS total_revenue_brl,
    ROUND(AVG(total_order_value)::NUMERIC, 2) AS average_order_value_brl
FROM fact_orders
WHERE order_status = 'delivered' AND payment_installments IS NOT NULL
GROUP BY payment_installments
ORDER BY payment_installments ASC;
