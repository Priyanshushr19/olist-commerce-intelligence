# E-Commerce Intelligence Platform: System Architecture & Data Modeling

## 1. End-to-End Data Pipeline Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["1. Raw Ingestion Layer (PostgreSQL / Relational)"]
        R1[olist_customers_dataset.csv] --> T1[(customers)]
        R2[olist_orders_dataset.csv] --> T2[(orders)]
        R3[olist_order_items_dataset.csv] --> T3[(order_items)]
        R4[olist_order_payments_dataset.csv] --> T4[(order_payments)]
        R5[olist_order_reviews_dataset.csv] --> T5[(order_reviews)]
        R6[olist_products_dataset.csv] --> T6[(products)]
        R7[olist_sellers_dataset.csv] --> T7[(sellers)]
        R8[product_category_name_translation.csv] --> T8[(translations)]
        R9[olist_geolocation_dataset.csv] --> T9[(geolocation)]
    end

    subgraph Staging ["2. Quality & Staging Transformations (SQL Views)"]
        T9 --> S1[stg_geolocation_dedup]
        T6 & T8 --> S2[stg_products_cleaned]
        T4 --> S3[stg_order_payments_agg]
        T3 --> S4[stg_order_items_agg]
        T5 --> S5[stg_order_reviews_agg]
        T1 & T2 --> S6[stg_orders_cleaned]
    end

    subgraph StarSchema ["3. Kimball Dimensional Model (Star Schema)"]
        S1 --> DG[dim_geolocation]
        S2 --> DP[dim_products]
        T7 & S1 --> DS[dim_sellers]
        T1 & S4 & S1 --> DC[dim_customers]
        CAL[Calendar Generator] --> DD[dim_dates]
        S6 & S3 & S4 & S5 --> FO[fact_orders]
        T3 & T2 & T1 --> FOI[fact_order_items]
    end

    subgraph Consumption ["4. Analytics & BI Consumption"]
        FO & FOI & DC & DP & DS & DD --> PBI[Power BI Desktop Dashboards]
        FO & DC --> PY[Python EDA & Customer Segmentation]
        FO & FOI --> SQL[Advanced SQL Business Queries]
    end
```

---

## 2. Kimball Star Schema Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    dim_dates ||--o{ fact_orders : "order_date_id"
    dim_dates ||--o{ fact_order_items : "order_date_id"
    dim_customers ||--o{ fact_orders : "customer_unique_id"
    dim_customers ||--o{ fact_order_items : "customer_unique_id"
    dim_products ||--o{ fact_order_items : "product_id"
    dim_sellers ||--o{ fact_order_items : "seller_id"
    fact_orders ||--o{ fact_order_items : "order_id"
    dim_geolocation ||--o{ dim_customers : "zip_code_prefix"
    dim_geolocation ||--o{ dim_sellers : "zip_code_prefix"

    dim_dates {
        DATE date_id PK
        INT year
        INT quarter
        INT month
        VARCHAR month_name
        VARCHAR year_month
        INT is_weekend
    }

    dim_customers {
        VARCHAR customer_unique_id PK
        TIMESTAMP first_order_timestamp
        TIMESTAMP latest_order_timestamp
        INT lifetime_orders_count
        NUMERIC lifetime_spend
        INT is_repeat_customer
        VARCHAR customer_city
        VARCHAR customer_state
        INT zip_code_prefix FK
    }

    dim_products {
        VARCHAR product_id PK
        VARCHAR product_category_name_en
        VARCHAR product_category_name_pt
        NUMERIC product_weight_g
        NUMERIC product_volume_cm3
        INT product_photos_qty
    }

    dim_sellers {
        VARCHAR seller_id PK
        VARCHAR seller_city
        VARCHAR seller_state
        INT zip_code_prefix FK
        NUMERIC latitude
        NUMERIC longitude
    }

    dim_geolocation {
        INT zip_code_prefix PK
        NUMERIC latitude
        NUMERIC longitude
        VARCHAR canonical_city
        VARCHAR state
    }

    fact_orders {
        VARCHAR order_id PK
        VARCHAR customer_unique_id FK
        VARCHAR customer_id
        DATE order_date_id FK
        VARCHAR order_status
        NUMERIC delivery_duration_days
        NUMERIC delay_days
        INT is_delayed
        INT items_count
        NUMERIC total_items_value
        NUMERIC total_freight_value
        NUMERIC total_order_value
        NUMERIC total_payment_value
        VARCHAR primary_payment_type
        INT payment_installments
        NUMERIC review_score
    }

    fact_order_items {
        VARCHAR order_id FK
        INT order_item_id PK
        VARCHAR product_id FK
        VARCHAR seller_id FK
        VARCHAR customer_unique_id FK
        DATE order_date_id FK
        NUMERIC item_price
        NUMERIC item_freight
        NUMERIC item_total_value
    }
```

---

## 3. Core Analytics Engineering Decisions

### Decision 1: Resolving the Customer Identity Problem
- **The Issue**: In the raw dataset, `customer_id` is generated afresh for each order.
- **The Solution**: We model `dim_customers` at the grain of `customer_unique_id`. This correctly identifies repeat buyers (2,997 customers with 2+ orders) and accurately computes customer lifetime value (CLV), tenure, and acquisition cohort assignment.

### Decision 2: Elimination of Join Fan-Out Anomalies
- **The Issue**: Joining `order_items` (112,650 rows) directly with `order_payments` (103,886 rows) creates a Cartesian product on orders with multiple items and multiple payment methods, resulting in artificially inflated revenue figures.
- **The Solution**: We introduce pre-aggregated staging views (`stg_order_items_agg` and `stg_order_payments_agg`). In `fact_orders`, order-level revenue, freight, and payments are strictly 1:1, guaranteeing 100% financial reconciliation without duplicate sums.

### Decision 3: Spatial De-duplication of Geolocation
- **The Issue**: `olist_geolocation_dataset.csv` contains 1,000,163 rows with over 261,831 exact duplicates and multiple GPS coordinates per zip code prefix.
- **The Solution**: We group by `geolocation_zip_code_prefix`, computing the median centroid coordinate and the canonical mode city/state name. This compacts 1 million records into 19,015 clean dimension rows (`dim_geolocation`), preventing join explosions and accelerating Power BI geospatial rendering.

### Decision 4: Missing Category Translation Fallbacks
- **The Issue**: Two categories (`pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`) are missing from the Portuguese-to-English translation dictionary, and 610 products have NULL categories.
- **The Solution**: In `stg_products_cleaned`, we implement explicit fallback mapping:
  - `'pc_gamer'` -> `'pc_gamer'`
  - `'portateis_cozinha_e_preparadores_de_alimentos'` -> `'small_kitchen_appliances'`
  - NULL -> `'unspecified'`
  This ensures zero unmapped records in the production reporting catalog.
