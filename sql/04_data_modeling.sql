-- ============================================================================
-- SCRIPT 04: KIMBALL DIMENSIONAL MODELING (STAR SCHEMA)
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Purpose: Builds analytical Star Schema comprising dimension and fact tables
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. DIMENSION: DATE (Calendar dimension for time-intelligence)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW dim_dates AS
WITH date_series AS (
    SELECT CAST('2016-01-01' AS DATE) + (i * INTERVAL '1 day') AS date_actual
    FROM generate_series(0, 1095) AS s(i) -- Covers 2016 through 2018
)
SELECT 
    CAST(date_actual AS DATE) AS date_id,
    EXTRACT(YEAR FROM date_actual)::INTEGER AS year,
    EXTRACT(QUARTER FROM date_actual)::INTEGER AS quarter,
    EXTRACT(MONTH FROM date_actual)::INTEGER AS month,
    CASE EXTRACT(MONTH FROM date_actual)::INTEGER
        WHEN 1 THEN 'January'
        WHEN 2 THEN 'February'
        WHEN 3 THEN 'March'
        WHEN 4 THEN 'April'
        WHEN 5 THEN 'May'
        WHEN 6 THEN 'June'
        WHEN 7 THEN 'July'
        WHEN 8 THEN 'August'
        WHEN 9 THEN 'September'
        WHEN 10 THEN 'October'
        WHEN 11 THEN 'November'
        WHEN 12 THEN 'December'
    END AS month_name,
    CASE EXTRACT(MONTH FROM date_actual)::INTEGER
        WHEN 1 THEN 'Jan'
        WHEN 2 THEN 'Feb'
        WHEN 3 THEN 'Mar'
        WHEN 4 THEN 'Apr'
        WHEN 5 THEN 'May'
        WHEN 6 THEN 'Jun'
        WHEN 7 THEN 'Jul'
        WHEN 8 THEN 'Aug'
        WHEN 9 THEN 'Sep'
        WHEN 10 THEN 'Oct'
        WHEN 11 THEN 'Nov'
        WHEN 12 THEN 'Dec'
    END AS month_short,
    EXTRACT(WEEK FROM date_actual)::INTEGER AS week_of_year,
    EXTRACT(DAY FROM date_actual)::INTEGER AS day_of_month,
    EXTRACT(DOW FROM date_actual)::INTEGER AS day_of_week,
    CASE EXTRACT(DOW FROM date_actual)::INTEGER
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS day_name,
    CASE WHEN EXTRACT(DOW FROM date_actual)::INTEGER IN (0, 6) THEN 1 ELSE 0 END AS is_weekend,
    CAST(EXTRACT(YEAR FROM date_actual) AS VARCHAR) || '-' || LPAD(CAST(EXTRACT(MONTH FROM date_actual) AS VARCHAR), 2, '0') AS year_month
FROM date_series;

-- ----------------------------------------------------------------------------
-- 2. DIMENSION: PRODUCTS (Catalog Master Dimension)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW dim_products AS
SELECT 
    product_id,
    product_category_name_pt,
    product_category_name_en,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm,
    product_volume_cm3,
    product_photos_qty,
    product_description_length
FROM stg_products_cleaned;

-- ----------------------------------------------------------------------------
-- 3. DIMENSION: SELLERS (Merchant Master Dimension)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW dim_sellers AS
SELECT 
    s.seller_id,
    s.seller_zip_code_prefix AS zip_code_prefix,
    s.seller_city,
    s.seller_state,
    g.latitude,
    g.longitude
FROM sellers s
LEFT JOIN stg_geolocation_dedup g 
    ON s.seller_zip_code_prefix = g.zip_code_prefix;

-- ----------------------------------------------------------------------------
-- 4. DIMENSION: CUSTOMERS (Unique Person Grain: 96,096 distinct customers)
-- Consolidates order history to provide customer-level lifetime metrics
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW dim_customers AS
WITH customer_orders_summary AS (
    SELECT 
        c.customer_unique_id,
        MIN(o.order_purchase_timestamp) AS first_order_timestamp,
        MAX(o.order_purchase_timestamp) AS latest_order_timestamp,
        COUNT(DISTINCT o.order_id) AS lifetime_orders_count,
        SUM(COALESCE(i.calculated_order_gross_value, 0)) AS lifetime_spend,
        -- Primary address attributes from most recent order
        (ARRAY_AGG(c.customer_city ORDER BY o.order_purchase_timestamp DESC))[1] AS customer_city,
        (ARRAY_AGG(c.customer_state ORDER BY o.order_purchase_timestamp DESC))[1] AS customer_state,
        (ARRAY_AGG(c.customer_zip_code_prefix ORDER BY o.order_purchase_timestamp DESC))[1] AS zip_code_prefix
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    LEFT JOIN stg_order_items_agg i ON o.order_id = i.order_id
    GROUP BY c.customer_unique_id
)
SELECT 
    s.customer_unique_id,
    s.first_order_timestamp,
    s.latest_order_timestamp,
    ROUND(EXTRACT(EPOCH FROM (s.latest_order_timestamp - s.first_order_timestamp))::NUMERIC / 86400.0, 1) AS customer_tenure_days,
    s.lifetime_orders_count,
    ROUND(s.lifetime_spend::NUMERIC, 2) AS lifetime_spend,
    CASE WHEN s.lifetime_orders_count > 1 THEN 1 ELSE 0 END AS is_repeat_customer,
    s.customer_city,
    s.customer_state,
    s.zip_code_prefix,
    g.latitude,
    g.longitude
FROM customer_orders_summary s
LEFT JOIN stg_geolocation_dedup g 
    ON s.zip_code_prefix = g.zip_code_prefix;

-- ----------------------------------------------------------------------------
-- 5. FACT: ORDERS (Grain = 1 row per order)
-- Enriched with pre-aggregated financials, delay metrics, and review scores
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW fact_orders AS
SELECT 
    o.order_id,
    o.customer_id,
    o.customer_unique_id,
    CAST(o.order_purchase_timestamp AS DATE) AS order_date_id,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    o.dispatch_lead_time_days,
    o.delivery_duration_days,
    o.estimated_duration_days,
    o.delay_days,
    o.is_delayed,
    COALESCE(i.total_items_count, 0) AS items_count,
    COALESCE(i.distinct_products_count, 0) AS distinct_products_count,
    COALESCE(i.total_items_value, 0.00) AS total_items_value,
    COALESCE(i.total_freight_value, 0.00) AS total_freight_value,
    COALESCE(i.calculated_order_gross_value, 0.00) AS total_order_value,
    COALESCE(p.total_payment_value, 0.00) AS total_payment_value,
    p.primary_payment_type,
    COALESCE(p.max_installments, 1) AS payment_installments,
    COALESCE(r.avg_review_score, NULL) AS review_score,
    COALESCE(r.has_review_comment, 0) AS has_review_comment
FROM stg_orders_cleaned o
LEFT JOIN stg_order_items_agg i ON o.order_id = i.order_id
LEFT JOIN stg_order_payments_agg p ON o.order_id = p.order_id
LEFT JOIN stg_order_reviews_agg r ON o.order_id = r.order_id;

-- ----------------------------------------------------------------------------
-- 6. FACT: ORDER ITEMS (Grain = 1 row per line item ordered)
-- Detailed item transaction facts for product, seller, and category analysis
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW fact_order_items AS
SELECT 
    oi.order_id,
    oi.order_item_id,
    oi.product_id,
    oi.seller_id,
    c.customer_unique_id,
    CAST(o.order_purchase_timestamp AS DATE) AS order_date_id,
    o.order_status,
    oi.shipping_limit_date,
    oi.price AS item_price,
    oi.freight_value AS item_freight,
    ROUND((oi.price + oi.freight_value)::NUMERIC, 2) AS item_total_value
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id;
