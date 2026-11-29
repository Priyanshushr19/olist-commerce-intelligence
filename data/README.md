# Data Directory Architecture

This directory stores raw and processed data assets for the E-Commerce Product & Customer Intelligence Platform.

```
data/
├── raw/                      # Original, immutable raw CSV files from Olist
│   ├── olist_customers_dataset.csv
│   ├── olist_geolocation_dataset.csv
│   ├── olist_orders_dataset.csv
│   ├── olist_order_items_dataset.csv
│   ├── olist_order_payments_dataset.csv
│   ├── olist_order_reviews_dataset.csv
│   ├── olist_products_dataset.csv
│   ├── olist_sellers_dataset.csv
│   └── product_category_name_translation.csv
│
├── processed/                # Production Kimball Star Schema datasets (Parquet & CSV)
│   ├── dim_dates.parquet / .csv
│   ├── dim_customers.parquet / .csv
│   ├── dim_products.parquet / .csv
│   ├── dim_sellers.parquet / .csv
│   ├── dim_geolocation.parquet / .csv
│   ├── fact_orders.parquet / .csv
│   └── fact_order_items.parquet / .csv
│
├── qa/                       # KPI catalog and automated reconciliation test cases
│   ├── olist_checks.json
│   └── olist_kpis.tsv
│
└── ecommerce.duckdb         # Embedded relational analytical database
```

## Storage Formats
1. **Parquet (`.parquet`)**: Columnar, Snappy-compressed format optimized for Python (Pandas/Polars) and modern BI tools. Parquet reduces disk size by up to 80% and drastically cuts query I/O latency.
2. **CSV (`.csv`)**: Standard universal format provided for Power BI Desktop direct import, Excel inspection, and legacy database loaders.
