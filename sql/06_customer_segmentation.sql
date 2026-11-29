-- ============================================================================
-- SCRIPT 06: ADVANCED SQL RFM CUSTOMER SEGMENTATION
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Queries: Queries 15 to 18 (End-to-End SQL RFM Model)
-- ============================================================================

-- ============================================================================
-- QUERY 15: Extraction of Customer-Level Raw RFM Metrics
-- Business Question: What are the Recency (days since last purchase), 
-- Frequency (total orders), and Monetary Value (total spend) for each unique customer?
-- ============================================================================
WITH dataset_cutoff AS (
    -- Anchor analysis date to the day after the last recorded order in the platform
    SELECT MAX(order_purchase_timestamp) + INTERVAL '1 day' AS reference_date
    FROM fact_orders
    WHERE order_status = 'delivered'
)
SELECT 
    fo.customer_unique_id,
    ROUND(EXTRACT(EPOCH FROM (ref.reference_date - MAX(fo.order_purchase_timestamp)))::NUMERIC / 86400.0, 0)::INTEGER AS recency_days,
    COUNT(DISTINCT fo.order_id) AS frequency_orders,
    ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS monetary_spend_brl,
    MIN(fo.order_purchase_timestamp) AS first_order_date,
    MAX(fo.order_purchase_timestamp) AS last_order_date
FROM fact_orders fo
CROSS JOIN dataset_cutoff ref
WHERE fo.order_status = 'delivered'
GROUP BY fo.customer_unique_id, ref.reference_date
LIMIT 20;

-- ============================================================================
-- QUERY 16: RFM Score Assignment (Quantiles & Business Rules)
-- Business Question: How can we assign standardized 1-to-5 scores for R, F, and M 
-- while accounting for the heavy tie distribution in purchase frequency (97% single purchases)?
-- ============================================================================
WITH dataset_cutoff AS (
    SELECT MAX(order_purchase_timestamp) + INTERVAL '1 day' AS reference_date
    FROM fact_orders
    WHERE order_status = 'delivered'
),
raw_rfm AS (
    SELECT 
        fo.customer_unique_id,
        ROUND(EXTRACT(EPOCH FROM (ref.reference_date - MAX(fo.order_purchase_timestamp)))::NUMERIC / 86400.0, 0)::INTEGER AS recency_days,
        COUNT(DISTINCT fo.order_id) AS frequency_orders,
        SUM(fo.total_order_value) AS monetary_spend
    FROM fact_orders fo
    CROSS JOIN dataset_cutoff ref
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id, ref.reference_date
),
rfm_scores AS (
    SELECT 
        customer_unique_id,
        recency_days,
        frequency_orders,
        monetary_spend,
        -- Recency: Inverted quintiles (1 = Long ago, 5 = Very recent)
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- Frequency: Business-rule tiering due to 97% single-order distribution
        CASE 
            WHEN frequency_orders = 1 THEN 1
            WHEN frequency_orders = 2 THEN 3
            WHEN frequency_orders = 3 THEN 4
            ELSE 5 
        END AS f_score,
        -- Monetary: Standard quintiles (1 = Lowest spend, 5 = Highest spend)
        NTILE(5) OVER (ORDER BY monetary_spend ASC) AS m_score
    FROM raw_rfm
)
SELECT 
    customer_unique_id,
    recency_days,
    frequency_orders,
    ROUND(monetary_spend::NUMERIC, 2) AS monetary_spend_brl,
    r_score,
    f_score,
    m_score,
    (r_score::VARCHAR || f_score::VARCHAR || m_score::VARCHAR) AS rfm_combined_code
FROM rfm_scores
LIMIT 20;

-- ============================================================================
-- QUERY 17: Customer Persona Segmentation Logic
-- Business Question: How do we categorize customers into actionable business segments 
-- (Champions, Loyal, Potential Loyalists, New, At Risk, Lost)?
-- ============================================================================
WITH dataset_cutoff AS (
    SELECT MAX(order_purchase_timestamp) + INTERVAL '1 day' AS reference_date
    FROM fact_orders
    WHERE order_status = 'delivered'
),
raw_rfm AS (
    SELECT 
        fo.customer_unique_id,
        ROUND(EXTRACT(EPOCH FROM (ref.reference_date - MAX(fo.order_purchase_timestamp)))::NUMERIC / 86400.0, 0)::INTEGER AS recency_days,
        COUNT(DISTINCT fo.order_id) AS frequency_orders,
        SUM(fo.total_order_value) AS monetary_spend
    FROM fact_orders fo
    CROSS JOIN dataset_cutoff ref
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id, ref.reference_date
),
scored_rfm AS (
    SELECT 
        customer_unique_id,
        recency_days,
        frequency_orders,
        monetary_spend,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        CASE 
            WHEN frequency_orders = 1 THEN 1
            WHEN frequency_orders = 2 THEN 3
            WHEN frequency_orders = 3 THEN 4
            ELSE 5 
        END AS f_score,
        NTILE(5) OVER (ORDER BY monetary_spend ASC) AS m_score
    FROM raw_rfm
)
SELECT 
    customer_unique_id,
    recency_days,
    frequency_orders,
    ROUND(monetary_spend::NUMERIC, 2) AS monetary_spend_brl,
    r_score, f_score, m_score,
    CASE 
        WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 4 THEN 'Champions'
        WHEN f_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score = 1 AND m_score >= 3 THEN 'Potential Loyalists'
        WHEN r_score >= 4 AND f_score = 1 AND m_score < 3 THEN 'New Customers'
        WHEN r_score BETWEEN 2 AND 3 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score BETWEEN 2 AND 3 AND f_score < 3 THEN 'Needs Attention'
        WHEN r_score = 1 AND f_score >= 3 THEN 'Cant Lose Them'
        ELSE 'Lost Customers'
    END AS customer_segment
FROM scored_rfm
LIMIT 25;

-- ============================================================================
-- QUERY 18: Strategic RFM Segment Performance Scorecard
-- Business Question: What is the business footprint of each customer segment? 
-- What proportion of total revenue and customer count does each segment represent?
-- ============================================================================
WITH dataset_cutoff AS (
    SELECT MAX(order_purchase_timestamp) + INTERVAL '1 day' AS reference_date
    FROM fact_orders
    WHERE order_status = 'delivered'
),
raw_rfm AS (
    SELECT 
        fo.customer_unique_id,
        ROUND(EXTRACT(EPOCH FROM (ref.reference_date - MAX(fo.order_purchase_timestamp)))::NUMERIC / 86400.0, 0)::INTEGER AS recency_days,
        COUNT(DISTINCT fo.order_id) AS frequency_orders,
        SUM(fo.total_order_value) AS monetary_spend
    FROM fact_orders fo
    CROSS JOIN dataset_cutoff ref
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id, ref.reference_date
),
scored_rfm AS (
    SELECT 
        customer_unique_id,
        recency_days,
        frequency_orders,
        monetary_spend,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        CASE 
            WHEN frequency_orders = 1 THEN 1
            WHEN frequency_orders = 2 THEN 3
            WHEN frequency_orders = 3 THEN 4
            ELSE 5 
        END AS f_score,
        NTILE(5) OVER (ORDER BY monetary_spend ASC) AS m_score
    FROM raw_rfm
),
segmented_rfm AS (
    SELECT 
        customer_unique_id,
        recency_days,
        frequency_orders,
        monetary_spend,
        CASE 
            WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 4 THEN 'Champions'
            WHEN f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score = 1 AND m_score >= 3 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1 AND m_score < 3 THEN 'New Customers'
            WHEN r_score BETWEEN 2 AND 3 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score BETWEEN 2 AND 3 AND f_score < 3 THEN 'Needs Attention'
            WHEN r_score = 1 AND f_score >= 3 THEN 'Cant Lose Them'
            ELSE 'Lost Customers'
        END AS customer_segment
    FROM scored_rfm
)
SELECT 
    customer_segment,
    COUNT(customer_unique_id) AS total_customers,
    ROUND((COUNT(customer_unique_id)::NUMERIC / SUM(COUNT(customer_unique_id)) OVER () * 100), 2) AS customer_share_pct,
    ROUND(SUM(monetary_spend)::NUMERIC, 2) AS total_revenue_brl,
    ROUND((SUM(monetary_spend) / SUM(SUM(monetary_spend)) OVER () * 100)::NUMERIC, 2) AS revenue_share_pct,
    ROUND(AVG(monetary_spend)::NUMERIC, 2) AS average_clv_brl,
    ROUND(AVG(recency_days)::NUMERIC, 0) AS avg_recency_days,
    ROUND(AVG(frequency_orders)::NUMERIC, 2) AS avg_orders_per_customer
FROM segmented_rfm
GROUP BY customer_segment
ORDER BY total_revenue_brl DESC;
