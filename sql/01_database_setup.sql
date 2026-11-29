-- ============================================================================
-- SCRIPT 01: DATABASE SETUP & DDL SCHEMA DEFINITION
-- Platform: PostgreSQL (Compatible with PostgreSQL 12+, DuckDB, and Supabase)
-- Project: E-Commerce Product & Customer Intelligence Platform (Olist)
-- ============================================================================

-- Clean slate initialization: Drop tables in reverse dependency order
DROP TABLE IF EXISTS order_reviews CASCADE;
DROP TABLE IF EXISTS order_payments CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS sellers CASCADE;
DROP TABLE IF EXISTS product_category_name_translation CASCADE;
DROP TABLE IF EXISTS geolocation CASCADE;

-- ----------------------------------------------------------------------------
-- 1. CUSTOMERS TABLE (Order-scoped customer representation)
-- Note: 'customer_id' is unique per order transaction.
-- 'customer_unique_id' is the persistent identifier for the physical person.
-- ----------------------------------------------------------------------------
CREATE TABLE customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_zip_code_prefix INTEGER NOT NULL,
    customer_city VARCHAR(100) NOT NULL,
    customer_state VARCHAR(2) NOT NULL
);

CREATE INDEX idx_customers_unique_id ON customers (customer_unique_id);
CREATE INDEX idx_customers_state ON customers (customer_state);
CREATE INDEX idx_customers_zip ON customers (customer_zip_code_prefix);

-- ----------------------------------------------------------------------------
-- 2. GEOLOCATION TABLE (Spatial and regional mapping data)
-- Note: Contains multiple coordinates per zip code prefix; requires aggregation.
-- ----------------------------------------------------------------------------
CREATE TABLE geolocation (
    geolocation_zip_code_prefix INTEGER NOT NULL,
    geolocation_lat NUMERIC(10, 8) NOT NULL,
    geolocation_lng NUMERIC(11, 8) NOT NULL,
    geolocation_city VARCHAR(100) NOT NULL,
    geolocation_state VARCHAR(2) NOT NULL
);

CREATE INDEX idx_geolocation_zip ON geolocation (geolocation_zip_code_prefix);

-- ----------------------------------------------------------------------------
-- 3. SELLERS TABLE (Merchant profiles)
-- ----------------------------------------------------------------------------
CREATE TABLE sellers (
    seller_id VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix INTEGER NOT NULL,
    seller_city VARCHAR(100) NOT NULL,
    seller_state VARCHAR(2) NOT NULL
);

CREATE INDEX idx_sellers_state ON sellers (seller_state);
CREATE INDEX idx_sellers_zip ON sellers (seller_zip_code_prefix);

-- ----------------------------------------------------------------------------
-- 4. PRODUCT CATEGORY TRANSLATION (Portuguese to English dictionary)
-- ----------------------------------------------------------------------------
CREATE TABLE product_category_name_translation (
    product_category_name VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100) NOT NULL
);

-- ----------------------------------------------------------------------------
-- 5. PRODUCTS TABLE (Item master catalog)
-- ----------------------------------------------------------------------------
CREATE TABLE products (
    product_id VARCHAR(32) PRIMARY KEY,
    product_category_name VARCHAR(100),
    product_name_lenght INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty INTEGER,
    product_weight_g NUMERIC(10, 2),
    product_length_cm NUMERIC(10, 2),
    product_height_cm NUMERIC(10, 2),
    product_width_cm NUMERIC(10, 2)
);

CREATE INDEX idx_products_category ON products (product_category_name);

-- ----------------------------------------------------------------------------
-- 6. ORDERS TABLE (Order header lifecycle and milestone timestamps)
-- ----------------------------------------------------------------------------
CREATE TABLE orders (
    order_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers (customer_id),
    order_status VARCHAR(20) NOT NULL,
    order_purchase_timestamp TIMESTAMP NOT NULL,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP NOT NULL
);

CREATE INDEX idx_orders_customer_id ON orders (customer_id);
CREATE INDEX idx_orders_purchase_timestamp ON orders (order_purchase_timestamp);
CREATE INDEX idx_orders_status ON orders (order_status);
CREATE INDEX idx_orders_delivered_customer_date ON orders (order_delivered_customer_date);

-- ----------------------------------------------------------------------------
-- 7. ORDER ITEMS TABLE (Line-item detail for fulfilled orders)
-- ----------------------------------------------------------------------------
CREATE TABLE order_items (
    order_id VARCHAR(32) NOT NULL REFERENCES orders (order_id),
    order_item_id INTEGER NOT NULL,
    product_id VARCHAR(32) NOT NULL REFERENCES products (product_id),
    seller_id VARCHAR(32) NOT NULL REFERENCES sellers (seller_id),
    shipping_limit_date TIMESTAMP NOT NULL,
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    freight_value NUMERIC(10, 2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE INDEX idx_order_items_order_id ON order_items (order_id);
CREATE INDEX idx_order_items_product_id ON order_items (product_id);
CREATE INDEX idx_order_items_seller_id ON order_items (seller_id);

-- ----------------------------------------------------------------------------
-- 8. ORDER PAYMENTS TABLE (Transaction payment details and installments)
-- ----------------------------------------------------------------------------
CREATE TABLE order_payments (
    order_id VARCHAR(32) NOT NULL REFERENCES orders (order_id),
    payment_sequential INTEGER NOT NULL,
    payment_type VARCHAR(20) NOT NULL,
    payment_installments INTEGER NOT NULL CHECK (payment_installments >= 0),
    payment_value NUMERIC(10, 2) NOT NULL CHECK (payment_value >= 0),
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE INDEX idx_order_payments_order_id ON order_payments (order_id);
CREATE INDEX idx_order_payments_type ON order_payments (payment_type);

-- ----------------------------------------------------------------------------
-- 9. ORDER REVIEWS TABLE (Customer feedback and satisfaction ratings)
-- ----------------------------------------------------------------------------
CREATE TABLE order_reviews (
    review_id VARCHAR(32) NOT NULL,
    order_id VARCHAR(32) NOT NULL REFERENCES orders (order_id),
    review_score INTEGER NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TIMESTAMP NOT NULL,
    review_answer_timestamp TIMESTAMP NOT NULL,
    PRIMARY KEY (review_id, order_id)
);

CREATE INDEX idx_order_reviews_order_id ON order_reviews (order_id);
CREATE INDEX idx_order_reviews_score ON order_reviews (review_score);
