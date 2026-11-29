-- ============================================================================
-- SCRIPT 03: DATA CLEANING & STAGING TRANSFORMATIONS
-- Platform: PostgreSQL / DuckDB
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- Purpose: Deduplicate geolocation, resolve missing category translations,
--          standardize lifecycle dates, and aggregate transactions to prevent fan-out.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. STAGING: DEDUPLICATED GEOLOCATION DIMENSION
-- Aggregate multiple coordinates per zip code prefix to median lat/lng
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_geolocation_dedup AS
WITH ranked_geo AS (
    SELECT 
        geolocation_zip_code_prefix AS zip_code_prefix,
        ROUND(AVG(geolocation_lat)::NUMERIC, 6) AS latitude,
        ROUND(AVG(geolocation_lng)::NUMERIC, 6) AS longitude,
        MODE() WITHIN GROUP (ORDER BY geolocation_city) AS canonical_city,
        MODE() WITHIN GROUP (ORDER BY geolocation_state) AS state
    FROM geolocation
    GROUP BY geolocation_zip_code_prefix
)
SELECT 
    zip_code_prefix,
    latitude,
    longitude,
    canonical_city,
    state
FROM ranked_geo;

-- ----------------------------------------------------------------------------
-- 2. STAGING: CLEANED & TRANSLATED PRODUCTS
-- Enrich with English category names and handle the 2 missing translation categories
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_products_cleaned AS
SELECT 
    p.product_id,
    COALESCE(p.product_category_name, 'unspecified') AS product_category_name_pt,
    CASE 
        WHEN p.product_category_name = 'pc_gamer' THEN 'pc_gamer'
        WHEN p.product_category_name = 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'small_kitchen_appliances'
        WHEN t.product_category_name_english IS NOT NULL THEN t.product_category_name_english
        WHEN p.product_category_name IS NULL THEN 'unspecified'
        ELSE p.product_category_name
    END AS product_category_name_en,
    COALESCE(p.product_name_lenght, 0) AS product_name_length,
    COALESCE(p.product_description_lenght, 0) AS product_description_length,
    COALESCE(p.product_photos_qty, 0) AS product_photos_qty,
    COALESCE(p.product_weight_g, 0) AS product_weight_g,
    COALESCE(p.product_length_cm, 0) AS product_length_cm,
    COALESCE(p.product_height_cm, 0) AS product_height_cm,
    COALESCE(p.product_width_cm, 0) AS product_width_cm,
    ROUND((COALESCE(p.product_length_cm, 0) * COALESCE(p.product_height_cm, 0) * COALESCE(p.product_width_cm, 0))::NUMERIC, 2) AS product_volume_cm3
FROM products p
LEFT JOIN product_category_name_translation t 
    ON p.product_category_name = t.product_category_name;

-- ----------------------------------------------------------------------------
-- 3. STAGING: AGGREGATED ORDER PAYMENTS (1:1 with Order)
-- Prevents fan-out duplicates when joining orders to payments
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_order_payments_agg AS
SELECT 
    order_id,
    ROUND(SUM(payment_value)::NUMERIC, 2) AS total_payment_value,
    MAX(payment_installments) AS max_installments,
    COUNT(payment_sequential) AS payment_methods_count,
    -- Dominant payment type by highest value contribution
    (ARRAY_AGG(payment_type ORDER BY payment_value DESC))[1] AS primary_payment_type
FROM order_payments
GROUP BY order_id;

-- ----------------------------------------------------------------------------
-- 4. STAGING: AGGREGATED ORDER ITEMS (1:1 with Order)
-- Pre-aggregates item totals, freight totals, and quantities per order
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_order_items_agg AS
SELECT 
    order_id,
    COUNT(order_item_id) AS total_items_count,
    COUNT(DISTINCT product_id) AS distinct_products_count,
    COUNT(DISTINCT seller_id) AS distinct_sellers_count,
    ROUND(SUM(price)::NUMERIC, 2) AS total_items_value,
    ROUND(SUM(freight_value)::NUMERIC, 2) AS total_freight_value,
    ROUND(SUM(price + freight_value)::NUMERIC, 2) AS calculated_order_gross_value
FROM order_items
GROUP BY order_id;

-- ----------------------------------------------------------------------------
-- 5. STAGING: AGGREGATED ORDER REVIEWS (1:1 with Order)
-- Averages review scores when multiple reviews exist for a single order
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_order_reviews_agg AS
SELECT 
    order_id,
    ROUND(AVG(review_score)::NUMERIC, 2) AS avg_review_score,
    ROUND(AVG(review_score))::INTEGER AS review_score_rounded,
    MAX(CASE WHEN review_comment_message IS NOT NULL AND TRIM(review_comment_message) <> '' THEN 1 ELSE 0 END) AS has_review_comment,
    MAX(review_creation_date) AS latest_review_date
FROM order_reviews
GROUP BY order_id;

-- ----------------------------------------------------------------------------
-- 6. STAGING: CLEANED ORDERS WITH LIFECYCLE METRICS
-- Calculates lead times, delivery duration, and delay indicators
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg_orders_cleaned AS
SELECT 
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    -- Time from purchase to carrier handover (days)
    ROUND(EXTRACT(EPOCH FROM (o.order_delivered_carrier_date - o.order_purchase_timestamp))::NUMERIC / 86400.0, 2) AS dispatch_lead_time_days,
    -- Total actual delivery time (days)
    ROUND(EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp))::NUMERIC / 86400.0, 2) AS delivery_duration_days,
    -- Target SLA delivery time (days)
    ROUND(EXTRACT(EPOCH FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp))::NUMERIC / 86400.0, 2) AS estimated_duration_days,
    -- Delivery delay: Days delivered after the estimated SLA date
    CASE 
        WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date 
        THEN ROUND(EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_estimated_delivery_date))::NUMERIC / 86400.0, 2)
        ELSE 0.00
    END AS delay_days,
    -- Delay binary flag: 1 = Late, 0 = On Time / Early
    CASE 
        WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 
        ELSE 0 
    END AS is_delayed
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id;
