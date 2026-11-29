-- ============================================================================
-- SCRIPT 07: SQL COHORT RETENTION ANALYSIS
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Queries: Queries 19 to 22 (Pure SQL Acquisition Cohort Matrix)
-- ============================================================================

-- ============================================================================
-- QUERY 19: Customer Acquisition Cohort Sizing & Initial Revenue
-- Business Question: How many new customers are acquired each month, 
-- and how much initial GMV does each monthly acquisition cohort generate?
-- ============================================================================
WITH customer_acquisition AS (
    SELECT 
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_purchase_timestamp)) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT 
    CAST(cohort_month AS DATE) AS cohort_month,
    COUNT(DISTINCT ca.customer_unique_id) AS new_customers_acquired,
    ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS cohort_month_0_gmv_brl,
    ROUND(AVG(fo.total_order_value)::NUMERIC, 2) AS cohort_month_0_aov_brl
FROM customer_acquisition ca
JOIN fact_orders fo ON ca.customer_unique_id = fo.customer_unique_id 
    AND DATE_TRUNC('month', fo.order_purchase_timestamp) = ca.cohort_month
WHERE fo.order_status = 'delivered'
GROUP BY cohort_month
ORDER BY cohort_month;

-- ============================================================================
-- QUERY 20: Cohort Activity by Elapsed Month (Cohort Index)
-- Business Question: Across all acquisition cohorts, how many customers return 
-- in Month 1, Month 2, Month 3, and beyond?
-- ============================================================================
WITH customer_first_order AS (
    SELECT 
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_purchase_timestamp)) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
customer_orders AS (
    SELECT 
        fo.customer_unique_id,
        cfo.cohort_month,
        DATE_TRUNC('month', fo.order_purchase_timestamp) AS order_month,
        -- Calculate integer elapsed months between acquisition and purchase
        (EXTRACT(YEAR FROM fo.order_purchase_timestamp) - EXTRACT(YEAR FROM cfo.cohort_month)) * 12 + 
        (EXTRACT(MONTH FROM fo.order_purchase_timestamp) - EXTRACT(MONTH FROM cfo.cohort_month)) AS cohort_index
    FROM fact_orders fo
    JOIN customer_first_order cfo ON fo.customer_unique_id = cfo.customer_unique_id
    WHERE fo.order_status = 'delivered'
)
SELECT 
    CAST(cohort_month AS DATE) AS cohort_month,
    cohort_index,
    COUNT(DISTINCT customer_unique_id) AS active_retained_customers
FROM customer_orders
GROUP BY cohort_month, cohort_index
ORDER BY cohort_month, cohort_index;

-- ============================================================================
-- QUERY 21: Full SQL Retention Matrix Pivot (Customer Headcount)
-- Business Question: Can we pivot cohort retention into an executive grid showing 
-- customer retention from Month 0 through Month 12?
-- ============================================================================
WITH customer_first_order AS (
    SELECT 
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_purchase_timestamp)) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
cohort_transactions AS (
    SELECT 
        fo.customer_unique_id,
        cfo.cohort_month,
        (EXTRACT(YEAR FROM fo.order_purchase_timestamp) - EXTRACT(YEAR FROM cfo.cohort_month)) * 12 + 
        (EXTRACT(MONTH FROM fo.order_purchase_timestamp) - EXTRACT(MONTH FROM cfo.cohort_month)) AS cohort_index
    FROM fact_orders fo
    JOIN customer_first_order cfo ON fo.customer_unique_id = cfo.customer_unique_id
    WHERE fo.order_status = 'delivered'
)
SELECT 
    CAST(cohort_month AS DATE) AS cohort_month,
    COUNT(DISTINCT CASE WHEN cohort_index = 0 THEN customer_unique_id END) AS month_0,
    COUNT(DISTINCT CASE WHEN cohort_index = 1 THEN customer_unique_id END) AS m1,
    COUNT(DISTINCT CASE WHEN cohort_index = 2 THEN customer_unique_id END) AS m2,
    COUNT(DISTINCT CASE WHEN cohort_index = 3 THEN customer_unique_id END) AS m3,
    COUNT(DISTINCT CASE WHEN cohort_index = 4 THEN customer_unique_id END) AS m4,
    COUNT(DISTINCT CASE WHEN cohort_index = 5 THEN customer_unique_id END) AS m5,
    COUNT(DISTINCT CASE WHEN cohort_index = 6 THEN customer_unique_id END) AS m6,
    COUNT(DISTINCT CASE WHEN cohort_index = 7 THEN customer_unique_id END) AS m7,
    COUNT(DISTINCT CASE WHEN cohort_index = 8 THEN customer_unique_id END) AS m8,
    COUNT(DISTINCT CASE WHEN cohort_index = 9 THEN customer_unique_id END) AS m9,
    COUNT(DISTINCT CASE WHEN cohort_index = 10 THEN customer_unique_id END) AS m10,
    COUNT(DISTINCT CASE WHEN cohort_index = 11 THEN customer_unique_id END) AS m11,
    COUNT(DISTINCT CASE WHEN cohort_index = 12 THEN customer_unique_id END) AS m12
FROM cohort_transactions
GROUP BY cohort_month
ORDER BY cohort_month;

-- ============================================================================
-- QUERY 22: Retention Rate Percentage Matrix (Relative % of Month 0)
-- Business Question: What percentage of newly acquired customers return each month? 
-- Where does the platform experience the steepest churn drop-off?
-- ============================================================================
WITH customer_first_order AS (
    SELECT 
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_purchase_timestamp)) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
cohort_transactions AS (
    SELECT 
        fo.customer_unique_id,
        cfo.cohort_month,
        (EXTRACT(YEAR FROM fo.order_purchase_timestamp) - EXTRACT(YEAR FROM cfo.cohort_month)) * 12 + 
        (EXTRACT(MONTH FROM fo.order_purchase_timestamp) - EXTRACT(MONTH FROM cfo.cohort_month)) AS cohort_index
    FROM fact_orders fo
    JOIN customer_first_order cfo ON fo.customer_unique_id = cfo.customer_unique_id
    WHERE fo.order_status = 'delivered'
),
cohort_counts AS (
    SELECT 
        cohort_month,
        COUNT(DISTINCT CASE WHEN cohort_index = 0 THEN customer_unique_id END) AS base_customers,
        COUNT(DISTINCT CASE WHEN cohort_index = 1 THEN customer_unique_id END) AS m1,
        COUNT(DISTINCT CASE WHEN cohort_index = 2 THEN customer_unique_id END) AS m2,
        COUNT(DISTINCT CASE WHEN cohort_index = 3 THEN customer_unique_id END) AS m3,
        COUNT(DISTINCT CASE WHEN cohort_index = 4 THEN customer_unique_id END) AS m4,
        COUNT(DISTINCT CASE WHEN cohort_index = 5 THEN customer_unique_id END) AS m5,
        COUNT(DISTINCT CASE WHEN cohort_index = 6 THEN customer_unique_id END) AS m6
    FROM cohort_transactions
    GROUP BY cohort_month
)
SELECT 
    CAST(cohort_month AS DATE) AS cohort_month,
    base_customers AS cohort_size,
    ROUND((m1::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m1_retention_pct,
    ROUND((m2::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m2_retention_pct,
    ROUND((m3::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m3_retention_pct,
    ROUND((m4::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m4_retention_pct,
    ROUND((m5::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m5_retention_pct,
    ROUND((m6::NUMERIC / NULLIF(base_customers, 0) * 100), 2) AS m6_retention_pct
FROM cohort_counts
WHERE base_customers > 50
ORDER BY cohort_month;
