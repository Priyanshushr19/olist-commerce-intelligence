-- ============================================================================
-- SCRIPT 08: ADVANCED SQL ANALYTICS & TIME-SERIES INTELLIGENCE
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Queries: Queries 23 to 28 (Window Functions, Pareto, MoM, Lead Times)
-- ============================================================================

-- ============================================================================
-- QUERY 23: Month-over-Month (MoM) Revenue & Order Growth Rate
-- Business Question: What is the monthly rate of growth in realized revenue and 
-- order volume using window functions?
-- ============================================================================
WITH monthly_metrics AS (
    SELECT 
        d.year,
        d.month,
        d.year_month,
        COUNT(DISTINCT fo.order_id) AS current_orders,
        ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS current_revenue
    FROM fact_orders fo
    JOIN dim_dates d ON fo.order_date_id = d.date_id
    WHERE fo.order_status = 'delivered'
    GROUP BY d.year, d.month, d.year_month
),
growth_calculation AS (
    SELECT 
        year_month,
        current_orders,
        LAG(current_orders, 1) OVER (ORDER BY year_month) AS previous_month_orders,
        current_revenue,
        LAG(current_revenue, 1) OVER (ORDER BY year_month) AS previous_month_revenue
    FROM monthly_metrics
)
SELECT 
    year_month,
    current_orders,
    previous_month_orders,
    ROUND(((current_orders - previous_month_orders)::NUMERIC / NULLIF(previous_month_orders, 0) * 100), 2) AS order_mom_growth_pct,
    current_revenue,
    previous_month_revenue,
    ROUND(((current_revenue - previous_month_revenue)::NUMERIC / NULLIF(previous_month_revenue, 0) * 100), 2) AS revenue_mom_growth_pct
FROM growth_calculation
ORDER BY year_month;

-- ============================================================================
-- QUERY 24: Cumulative Running Total of Revenue and Customer Base Expansion
-- Business Question: How has cumulative platform revenue and customer acquisition 
-- compounded over time?
-- ============================================================================
WITH monthly_platform_revenue AS (
    SELECT 
        d.year_month,
        ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS monthly_revenue,
        COUNT(DISTINCT fo.customer_unique_id) AS monthly_active_customers,
        COUNT(DISTINCT fo.order_id) AS monthly_orders
    FROM fact_orders fo
    JOIN dim_dates d ON fo.order_date_id = d.date_id
    WHERE fo.order_status = 'delivered'
    GROUP BY d.year_month
)
SELECT 
    year_month,
    monthly_orders,
    monthly_revenue,
    SUM(monthly_orders) OVER (ORDER BY year_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_orders,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY year_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)::NUMERIC, 2) AS cumulative_revenue_brl
FROM monthly_platform_revenue
ORDER BY year_month;

-- ============================================================================
-- QUERY 25: Pareto Principle (80/20 Rule) Category Revenue Concentration
-- Business Question: Does the 80/20 rule apply to product categories? 
-- What cumulative percentage of categories generates 80% of total revenue?
-- ============================================================================
WITH category_revenue AS (
    SELECT 
        p.product_category_name_en AS category,
        ROUND(SUM(foi.item_price)::NUMERIC, 2) AS total_revenue
    FROM fact_order_items foi
    JOIN dim_products p ON foi.product_id = p.product_id
    WHERE foi.order_status = 'delivered'
    GROUP BY p.product_category_name_en
),
ranked_categories AS (
    SELECT 
        category,
        total_revenue,
        SUM(total_revenue) OVER (ORDER BY total_revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_cumulative_revenue,
        SUM(total_revenue) OVER () AS total_platform_revenue,
        ROW_NUMBER() OVER (ORDER BY total_revenue DESC) AS category_rank,
        COUNT(*) OVER () AS total_categories_count
    FROM category_revenue
)
SELECT 
    category_rank,
    category,
    total_revenue,
    ROUND((running_cumulative_revenue / total_platform_revenue * 100)::NUMERIC, 2) AS cumulative_revenue_percentage,
    ROUND((category_rank::NUMERIC / total_categories_count * 100)::NUMERIC, 2) AS cumulative_category_percentage,
    CASE 
        WHEN (running_cumulative_revenue / total_platform_revenue) <= 0.80 THEN 'Top 80% Revenue Tier'
        ELSE 'Long Tail (Bottom 20% Tier)'
    END AS pareto_classification
FROM ranked_categories
ORDER BY category_rank;

-- ============================================================================
-- QUERY 26: Impact of Delivery Delays on Customer Satisfaction & Review Ratings
-- Business Question: What is the empirical relationship between delivery delays 
-- (on-time vs late) and customer review scores?
-- ============================================================================
SELECT 
    CASE 
        WHEN fo.is_delayed = 1 THEN 'Late Delivery (Breached SLA)'
        ELSE 'On-Time / Early Delivery'
    END AS delivery_performance,
    COUNT(fo.order_id) AS total_orders,
    ROUND(AVG(fo.delivery_duration_days)::NUMERIC, 1) AS avg_delivery_duration_days,
    ROUND(AVG(fo.delay_days)::NUMERIC, 1) AS avg_days_delayed,
    ROUND(AVG(fo.review_score)::NUMERIC, 2) AS avg_customer_review_score,
    -- Distribution of review scores
    ROUND((SUM(CASE WHEN fo.review_score = 5 THEN 1 ELSE 0 END)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS score_5_star_pct,
    ROUND((SUM(CASE WHEN fo.review_score = 1 THEN 1 ELSE 0 END)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS score_1_star_pct,
    ROUND((SUM(fo.has_review_comment)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS review_comment_rate_pct
FROM fact_orders fo
WHERE fo.order_status = 'delivered' AND fo.review_score IS NOT NULL
GROUP BY fo.is_delayed
ORDER BY fo.is_delayed DESC;

-- ============================================================================
-- QUERY 27: Repeat Customer Behavior & Purchase Interval Time Lag
-- Business Question: For customers who purchase more than once, what is the 
-- average number of days between their first and second purchase?
-- ============================================================================
WITH customer_order_sequence AS (
    SELECT 
        customer_unique_id,
        order_id,
        order_purchase_timestamp,
        ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp ASC) AS purchase_sequence,
        LEAD(order_purchase_timestamp, 1) OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp ASC) AS next_purchase_timestamp
    FROM fact_orders
    WHERE order_status = 'delivered'
),
repeat_interval AS (
    SELECT 
        customer_unique_id,
        order_purchase_timestamp AS first_order_date,
        next_purchase_timestamp AS second_order_date,
        ROUND(EXTRACT(EPOCH FROM (next_purchase_timestamp - order_purchase_timestamp))::NUMERIC / 86400.0, 1) AS days_to_repeat_purchase
    FROM customer_order_sequence
    WHERE purchase_sequence = 1 AND next_purchase_timestamp IS NOT NULL
)
SELECT 
    COUNT(customer_unique_id) AS total_repeat_customers_analyzed,
    ROUND(AVG(days_to_repeat_purchase)::NUMERIC, 1) AS avg_days_between_purchases,
    ROUND(MIN(days_to_repeat_purchase)::NUMERIC, 1) AS min_days_to_repeat,
    ROUND(MAX(days_to_repeat_purchase)::NUMERIC, 1) AS max_days_to_repeat,
    -- Distribution by interval tiers
    SUM(CASE WHEN days_to_repeat_purchase <= 30 THEN 1 ELSE 0 END) AS repeat_within_30_days,
    SUM(CASE WHEN days_to_repeat_purchase BETWEEN 31 AND 90 THEN 1 ELSE 0 END) AS repeat_within_90_days,
    SUM(CASE WHEN days_to_repeat_purchase BETWEEN 91 AND 180 THEN 1 ELSE 0 END) AS repeat_within_180_days,
    SUM(CASE WHEN days_to_repeat_purchase > 180 THEN 1 ELSE 0 END) AS repeat_after_180_days
FROM repeat_interval;

-- ============================================================================
-- QUERY 28: Seller SLA Adherence vs Review Ratings & Cancellation Loss
-- Business Question: How does seller fulfillment delay correlate with overall 
-- customer sentiment across high-volume sellers?
-- ============================================================================
WITH seller_metrics AS (
    SELECT 
        s.seller_id,
        s.seller_state,
        COUNT(DISTINCT fo.order_id) AS total_orders,
        ROUND(SUM(foi.item_price)::NUMERIC, 2) AS total_seller_sales,
        ROUND(AVG(fo.dispatch_lead_time_days)::NUMERIC, 1) AS avg_dispatch_days,
        ROUND((SUM(fo.is_delayed)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS late_delivery_rate_pct,
        ROUND(AVG(fo.review_score)::NUMERIC, 2) AS avg_seller_rating
    FROM fact_orders fo
    JOIN fact_order_items foi ON fo.order_id = foi.order_id
    JOIN dim_sellers s ON foi.seller_id = s.seller_id
    WHERE fo.order_status = 'delivered'
    GROUP BY s.seller_id, s.seller_state
    HAVING COUNT(DISTINCT fo.order_id) >= 100
)
SELECT 
    CASE 
        WHEN late_delivery_rate_pct < 5.0 THEN 'High Performer (<5% Delays)'
        WHEN late_delivery_rate_pct BETWEEN 5.0 AND 12.0 THEN 'Moderate Performer (5-12% Delays)'
        ELSE 'Underperformer (>12% Delays)'
    END AS seller_tier,
    COUNT(seller_id) AS seller_count,
    SUM(total_orders) AS total_orders_fulfilled,
    ROUND(SUM(total_seller_sales)::NUMERIC, 2) AS total_tier_sales_brl,
    ROUND(AVG(avg_dispatch_days)::NUMERIC, 1) AS avg_dispatch_days,
    ROUND(AVG(avg_seller_rating)::NUMERIC, 2) AS avg_customer_rating
FROM seller_metrics
GROUP BY seller_tier
ORDER BY avg_customer_rating DESC;
