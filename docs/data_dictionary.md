# E-Commerce Intelligence Platform: Data Dictionary

This document provides the definitive data dictionary for both the raw transactional ingestion layer and the Kimball Star-Schema analytical layer.

---

## 1. Raw Ingestion Layer (PostgreSQL / Relational)

### 1.1 `customers`
- **Grain**: 1 record per order transaction customer reference.
- **Primary Key**: `customer_id`
- **Columns**:
  - `customer_id` (VARCHAR(32), PK): Order-specific customer identifier.
  - `customer_unique_id` (VARCHAR(32), NOT NULL): Unique natural identifier for the physical person across all their orders.
  - `customer_zip_code_prefix` (INTEGER, NOT NULL): First 5 digits of Brazilian zip code.
  - `customer_city` (VARCHAR(100), NOT NULL): Customer residential city.
  - `customer_state` (VARCHAR(2), NOT NULL): Customer 2-letter Brazilian state code (e.g., SP, RJ, MG).

### 1.2 `orders`
- **Grain**: 1 record per order.
- **Primary Key**: `order_id`
- **Columns**:
  - `order_id` (VARCHAR(32), PK): Unique order transaction identifier.
  - `customer_id` (VARCHAR(32), FK -> `customers.customer_id`): Customer transaction key.
  - `order_status` (VARCHAR(20), NOT NULL): Lifecycle state (`delivered`, `shipped`, `canceled`, `invoiced`, `processing`, `unavailable`, `created`, `approved`).
  - `order_purchase_timestamp` (TIMESTAMP, NOT NULL): Date and time the order was placed by the customer.
  - `order_approved_at` (TIMESTAMP): Date and time payment was authorized/approved.
  - `order_delivered_carrier_date` (TIMESTAMP): Date and time package was handed over to logistics carrier.
  - `order_delivered_customer_date` (TIMESTAMP): Actual date and time package was delivered to the customer.
  - `order_estimated_delivery_date` (TIMESTAMP, NOT NULL): Target SLA delivery date communicated to customer at checkout.

### 1.3 `order_items`
- **Grain**: 1 record per line item within an order.
- **Primary Key**: Composite (`order_id`, `order_item_id`)
- **Columns**:
  - `order_id` (VARCHAR(32), FK -> `orders.order_id`): Order identifier.
  - `order_item_id` (INTEGER): Sequential line number (1, 2, 3...) of the item in the order.
  - `product_id` (VARCHAR(32), FK -> `products.product_id`): Product catalog identifier.
  - `seller_id` (VARCHAR(32), FK -> `sellers.seller_id`): Merchant fulfilling this item.
  - `shipping_limit_date` (TIMESTAMP, NOT NULL): Merchant fulfillment deadline to transfer package to carrier.
  - `price` (NUMERIC(10, 2), NOT NULL): Item selling price in BRL (Brazilian Real).
  - `freight_value` (NUMERIC(10, 2), NOT NULL): Freight shipping fee allocated to this item in BRL.

### 1.4 `order_payments`
- **Grain**: 1 record per payment transaction method per order.
- **Primary Key**: Composite (`order_id`, `payment_sequential`)
- **Columns**:
  - `order_id` (VARCHAR(32), FK -> `orders.order_id`): Order identifier.
  - `payment_sequential` (INTEGER): Payment method sequence number (1, 2, 3...) for split payments.
  - `payment_type` (VARCHAR(20), NOT NULL): Payment instrument (`credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined`).
  - `payment_installments` (INTEGER, NOT NULL): Number of installments chosen by customer.
  - `payment_value` (NUMERIC(10, 2), NOT NULL): Monetary amount paid in BRL.

### 1.5 `order_reviews`
- **Grain**: 1 record per review submission.
- **Primary Key**: Composite (`review_id`, `order_id`)
- **Columns**:
  - `review_id` (VARCHAR(32)): Review transaction identifier.
  - `order_id` (VARCHAR(32), FK -> `orders.order_id`): Order identifier.
  - `review_score` (INTEGER, NOT NULL): Customer satisfaction rating (1 = very dissatisfied to 5 = highly satisfied).
  - `review_comment_title` (TEXT): Title of written customer comment (nullable).
  - `review_comment_message` (TEXT): Detailed customer feedback message (nullable).
  - `review_creation_date` (TIMESTAMP, NOT NULL): Timestamp when review survey was sent to customer.
  - `review_answer_timestamp` (TIMESTAMP, NOT NULL): Timestamp when customer submitted feedback.

### 1.6 `products`
- **Grain**: 1 record per unique product SKU.
- **Primary Key**: `product_id`
- **Columns**:
  - `product_id` (VARCHAR(32), PK): Unique product identifier.
  - `product_category_name` (VARCHAR(100)): Original Portuguese category name.
  - `product_name_lenght` (INTEGER): Character length of product title.
  - `product_description_lenght` (INTEGER): Character length of product description text.
  - `product_photos_qty` (INTEGER): Number of published product photos.
  - `product_weight_g` (NUMERIC(10, 2)): Weight in grams.
  - `product_length_cm` / `height_cm` / `width_cm` (NUMERIC(10, 2)): Packaging physical dimensions in centimeters.

### 1.7 `sellers`
- **Grain**: 1 record per merchant/seller.
- **Primary Key**: `seller_id`
- **Columns**:
  - `seller_id` (VARCHAR(32), PK): Unique seller identifier.
  - `seller_zip_code_prefix` (INTEGER, NOT NULL): Seller location zip code prefix.
  - `seller_city` (VARCHAR(100), NOT NULL): Seller city.
  - `seller_state` (VARCHAR(2), NOT NULL): Seller 2-letter state code.

### 1.8 `geolocation`
- **Grain**: Spatial coordinate readings (multiple readings per zip code prefix).
- **Columns**:
  - `geolocation_zip_code_prefix` (INTEGER): Zip code prefix.
  - `geolocation_lat` (NUMERIC(10, 8)): Latitude coordinate.
  - `geolocation_lng` (NUMERIC(11, 8)): Longitude coordinate.
  - `geolocation_city` (VARCHAR(100)): City name.
  - `geolocation_state` (VARCHAR(2)): 2-letter state code.

---

## 2. Analytical Kimball Star-Schema Layer (`data/processed/`)

### 2.1 `fact_orders`
- **Grain**: Exactly 1 row per order (99,441 rows).
- **Primary Key**: `order_id`
- **Business Purpose**: Core transactional fact table containing financial totals, delivery lifecycle SLAs, delay calculations, and customer satisfaction ratings without fan-out inflation.
- **Key Columns**:
  - `order_id`: Primary key.
  - `customer_unique_id`: Persistent customer key (FK to `dim_customers`).
  - `customer_id`: Transactional customer key.
  - `order_date_id`: Date dimension foreign key (FK to `dim_dates`).
  - `order_status`: Order fulfillment status.
  - `dispatch_lead_time_days`: Elapsed days between order placement and carrier dispatch.
  - `delivery_duration_days`: Actual elapsed days between order placement and customer receipt.
  - `estimated_duration_days`: Promised SLA delivery window in days.
  - `is_delayed`: Binary indicator (1 if delivered after estimated date, 0 otherwise).
  - `delay_days`: Number of days delayed past SLA (0.00 if on-time).
  - `items_count`: Total items purchased in the order.
  - `distinct_products_count`: Number of distinct SKUs purchased.
  - `total_items_value`: Net item sales amount (BRL).
  - `total_freight_value`: Total freight shipping fee (BRL).
  - `total_order_value`: Gross merchandise value (Items + Freight in BRL).
  - `total_payment_value`: Actual payment processed (BRL).
  - `primary_payment_type`: Dominant payment instrument.
  - `payment_installments`: Maximum installment count selected.
  - `review_score`: Satisfaction rating (1.00 to 5.00).
  - `has_review_comment`: Binary flag (1 if text comment provided, 0 otherwise).

### 2.2 `fact_order_items`
- **Grain**: Exactly 1 row per order item line (112,650 rows).
- **Primary Key**: Composite (`order_id`, `order_item_id`)
- **Business Purpose**: Granular item fact table for deep product-level, seller-level, and basket-level analytics.
- **Key Columns**:
  - `order_id`: FK to `fact_orders`.
  - `order_item_id`: Sequential line item index.
  - `product_id`: FK to `dim_products`.
  - `seller_id`: FK to `dim_sellers`.
  - `customer_unique_id`: FK to `dim_customers`.
  - `order_date_id`: FK to `dim_dates`.
  - `item_price`: Price of the individual item line (BRL).
  - `item_freight`: Freight fee allocated to the item line (BRL).
  - `item_total_value`: Item gross value (Price + Freight).

### 2.3 `dim_customers`
- **Grain**: Exactly 1 row per physical person (96,096 unique customers).
- **Primary Key**: `customer_unique_id`
- **Business Purpose**: Customer dimension tracking historical behavior, tenure, lifetime spend, order frequency, and geolocation.
- **Key Columns**:
  - `customer_unique_id`: Primary key.
  - `first_order_timestamp`: Customer acquisition timestamp.
  - `latest_order_timestamp`: Most recent order timestamp.
  - `customer_tenure_days`: Days between first and most recent purchase.
  - `lifetime_orders_count`: Total orders placed.
  - `lifetime_spend`: Total historical gross spend across all orders (BRL).
  - `is_repeat_customer`: Binary indicator (1 if `lifetime_orders_count` > 1, 0 otherwise).
  - `customer_city`, `customer_state`, `zip_code_prefix`: Primary residential location.
  - `latitude`, `longitude`: Spatial coordinates from `dim_geolocation`.

### 2.4 `dim_products`
- **Grain**: Exactly 1 row per product SKU (32,951 products).
- **Primary Key**: `product_id`
- **Key Columns**:
  - `product_id`: Primary key.
  - `product_category_name_pt`: Original Portuguese category.
  - `product_category_name_en`: Clean English translation (with fallback mapping).
  - `product_weight_g`: Weight in grams.
  - `product_length_cm`, `height_cm`, `width_cm`: Dimensions in cm.
  - `product_volume_cm3`: Calculated cubic volume (`length * height * width`).
  - `product_photos_qty`: Number of listing images.

### 2.5 `dim_sellers`
- **Grain**: Exactly 1 row per merchant (3,095 sellers).
- **Primary Key**: `seller_id`
- **Key Columns**:
  - `seller_id`: Primary key.
  - `seller_city`, `seller_state`, `zip_code_prefix`: Merchant physical hub location.
  - `latitude`, `longitude`: Spatial coordinates from `dim_geolocation`.

### 2.6 `dim_dates`
- **Grain**: Exactly 1 row per calendar day (1,096 days from 2016-01-01 to 2018-12-31).
- **Primary Key**: `date_id` (DATE)
- **Key Columns**:
  - `date_id`: Primary key.
  - `year`, `quarter`, `month`, `month_name`, `month_short`, `week_of_year`, `day_of_month`, `day_of_week`, `day_name`, `is_weekend`, `year_month`.

### 2.7 `dim_geolocation`
- **Grain**: Exactly 1 row per zip code prefix (19,015 prefixes).
- **Primary Key**: `zip_code_prefix`
- **Key Columns**:
  - `zip_code_prefix`: 5-digit Brazilian postal code prefix.
  - `latitude`, `longitude`: Centroid median coordinates.
  - `canonical_city`, `state`: Canonical regional location.
