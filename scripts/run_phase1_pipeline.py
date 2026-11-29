#!/usr/bin/env python3
"""
Phase 1 Data Engineering & Quality Pipeline
Platform: PostgreSQL-compatible DuckDB Engine
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

This script automates:
1. Database initialization and DDL execution.
2. Ingestion of all 9 raw Olist CSV datasets.
3. Execution of automated data quality & integrity checks.
4. Transformation and execution of Kimball dimensional modeling.
5. Exporting processed star-schema tables to data/processed/ (Parquet & CSV).
"""

import os
import sys
import time
import duckdb
import pandas as pd

def run_pipeline():
    start_time = time.time()
    raw_dir = os.path.join("data", "raw")
    proc_dir = os.path.join("data", "processed")
    sql_dir = "sql"
    db_path = os.path.join("data", "ecommerce.duckdb")

    os.makedirs(proc_dir, exist_ok=True)
    print("=" * 70)
    print("STARTING PHASE 1: DATA ENGINEERING & QUALITY PIPELINE")
    print("=" * 70)

    # 1. Connect to DuckDB
    con = duckdb.connect(db_path)
    con.execute("PRAGMA threads=4;")

    # 2. Ingest raw CSVs into tables
    print("\n[STEP 1/5] Ingesting Raw CSV Files into Relational Tables...")
    table_csv_map = {
        "customers": "olist_customers_dataset.csv",
        "geolocation": "olist_geolocation_dataset.csv",
        "sellers": "olist_sellers_dataset.csv",
        "product_category_name_translation": "product_category_name_translation.csv",
        "products": "olist_products_dataset.csv",
        "orders": "olist_orders_dataset.csv",
        "order_items": "olist_order_items_dataset.csv",
        "order_payments": "olist_order_payments_dataset.csv",
        "order_reviews": "olist_order_reviews_dataset.csv"
    }

    for table, filename in table_csv_map.items():
        csv_path = os.path.join(raw_dir, filename).replace("\\", "/")
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Missing required CSV: {csv_path}")
        
        # Load directly using DuckDB optimized CSV scanner
        con.execute(f"DROP TABLE IF EXISTS {table} CASCADE;")
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto('{csv_path}', header=True);")
        count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  -> Table '{table}': {count:,} rows loaded.")

    # 3. Run Data Quality Checks
    print("\n[STEP 2/5] Running Automated Data Quality & Integrity Checks...")
    
    # 3A. Primary Key Duplicates Check
    pk_checks = [
        ("customers", "customer_id"),
        ("orders", "order_id"),
        ("products", "product_id"),
        ("sellers", "seller_id"),
        ("order_items", "order_id, order_item_id"),
        ("order_payments", "order_id, payment_sequential"),
        ("order_reviews", "review_id, order_id")
    ]
    print("\n  [Check 2A: Primary Key Uniqueness]")
    for table, pk_cols in pk_checks:
        dup_query = f"SELECT COUNT(*) FROM (SELECT {pk_cols} FROM {table} GROUP BY {pk_cols} HAVING COUNT(*) > 1);"
        dups = con.execute(dup_query).fetchone()[0]
        status = "PASSED (0 duplicates)" if dups == 0 else f"FAILED ({dups} duplicates)"
        print(f"    - {table} ({pk_cols}): {status}")

    # 3B. Referential Integrity & Orphan Checks
    print("\n  [Check 2B: Referential Integrity (Foreign Keys)]")
    fk_checks = [
        ("orders -> customers", "SELECT COUNT(*) FROM orders o LEFT JOIN customers c ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL;"),
        ("order_items -> orders", "SELECT COUNT(*) FROM order_items oi LEFT JOIN orders o ON oi.order_id = o.order_id WHERE o.order_id IS NULL;"),
        ("order_items -> products", "SELECT COUNT(*) FROM order_items oi LEFT JOIN products p ON oi.product_id = p.product_id WHERE p.product_id IS NULL;"),
        ("order_items -> sellers", "SELECT COUNT(*) FROM order_items oi LEFT JOIN sellers s ON oi.seller_id = s.seller_id WHERE s.seller_id IS NULL;"),
        ("order_payments -> orders", "SELECT COUNT(*) FROM order_payments op LEFT JOIN orders o ON op.order_id = o.order_id WHERE o.order_id IS NULL;"),
        ("order_reviews -> orders", "SELECT COUNT(*) FROM order_reviews r LEFT JOIN orders o ON r.order_id = o.order_id WHERE o.order_id IS NULL;")
    ]
    for rel_name, query in fk_checks:
        orphans = con.execute(query).fetchone()[0]
        status = "PASSED (0 orphans)" if orphans == 0 else f"FAILED ({orphans} orphans)"
        print(f"    - {rel_name}: {status}")

    # 3C. Temporal Logic & Anomalies
    print("\n  [Check 2C: Temporal Logic & Order Lifecycle]")
    temp_checks = [
        ("Delivered before purchase", "SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp;"),
        ("Approval before purchase", "SELECT COUNT(*) FROM orders WHERE order_approved_at < order_purchase_timestamp;"),
        ("Delivered status but NULL date", "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL;"),
        ("Canceled status but Delivered date present", "SELECT COUNT(*) FROM orders WHERE order_status = 'canceled' AND order_delivered_customer_date IS NOT NULL;")
    ]
    for test_name, query in temp_checks:
        anomalies = con.execute(query).fetchone()[0]
        print(f"    - {test_name}: {anomalies:,} records flagged")

    # 3D. Financial Integrity
    print("\n  [Check 2D: Financial Sanity]")
    fin_checks = [
        ("Negative/Zero Prices", "SELECT COUNT(*) FROM order_items WHERE price <= 0;"),
        ("Negative Freight Values", "SELECT COUNT(*) FROM order_items WHERE freight_value < 0;"),
        ("Negative Payment Values", "SELECT COUNT(*) FROM order_payments WHERE payment_value < 0;"),
        ("Zero Payment Values (Vouchers/Discounts)", "SELECT COUNT(*) FROM order_payments WHERE payment_value = 0;")
    ]
    for test_name, query in fin_checks:
        val = con.execute(query).fetchone()[0]
        print(f"    - {test_name}: {val:,}")

    # 3E. Category Translation Gaps
    print("\n  [Check 2E: Untranslated Product Categories]")
    untrans = con.execute("""
        SELECT DISTINCT p.product_category_name
        FROM products p
        LEFT JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name
        WHERE p.product_category_name IS NOT NULL AND t.product_category_name_english IS NULL;
    """).fetchall()
    untrans_cats = [r[0] for r in untrans]
    print(f"    - Categories without English translation: {untrans_cats}")

    # 4. Execute Data Cleaning & Transformations
    print("\n[STEP 3/5] Applying Data Cleaning & Staging Transformations (sql/03_data_cleaning.sql)...")
    with open(os.path.join(sql_dir, "03_data_cleaning.sql"), "r", encoding="utf-8") as f:
        cleaning_sql = f.read()
    # Split queries by semicolon and execute
    for stmt in cleaning_sql.split(";"):
        stmt = stmt.strip()
        if stmt:
            con.execute(stmt)
    print("  -> Staging views created successfully.")

    # 5. Execute Kimball Dimensional Modeling
    print("\n[STEP 4/5] Building Kimball Star Schema (sql/04_data_modeling.sql)...")
    with open(os.path.join(sql_dir, "04_data_modeling.sql"), "r", encoding="utf-8") as f:
        modeling_sql = f.read()
    for stmt in modeling_sql.split(";"):
        stmt = stmt.strip()
        if stmt:
            con.execute(stmt)
    print("  -> Star schema views built successfully.")

    # 6. Materialize Processed Datasets (Parquet & CSV)
    print("\n[STEP 5/5] Materializing Star Schema to data/processed/ (Parquet & CSV)...")
    export_tables = [
        ("dim_dates", "dim_dates"),
        ("dim_products", "dim_products"),
        ("dim_sellers", "dim_sellers"),
        ("dim_customers", "dim_customers"),
        ("stg_geolocation_dedup", "dim_geolocation"),
        ("fact_orders", "fact_orders"),
        ("fact_order_items", "fact_order_items")
    ]

    export_summary = []
    for source_view, out_name in export_tables:
        parquet_path = os.path.join(proc_dir, f"{out_name}.parquet").replace("\\", "/")
        csv_path = os.path.join(proc_dir, f"{out_name}.csv").replace("\\", "/")
        
        # Write Parquet (Snappy compression for ultra-fast Power BI / Python loading)
        con.execute(f"COPY (SELECT * FROM {source_view}) TO '{parquet_path}' (FORMAT PARQUET, COMPRESSION SNAPPY);")
        # Write CSV
        con.execute(f"COPY (SELECT * FROM {source_view}) TO '{csv_path}' (FORMAT CSV, HEADER);")
        
        # Verify row and column count
        row_count = con.execute(f"SELECT COUNT(*) FROM {source_view}").fetchone()[0]
        col_count = len(con.execute(f"SELECT * FROM {source_view} LIMIT 1").df().columns)
        file_size_mb = os.path.getsize(parquet_path) / (1024 * 1024)
        export_summary.append((out_name, row_count, col_count, f"{file_size_mb:.2f} MB"))
        print(f"  -> Exported '{out_name}': {row_count:,} rows | {col_count} cols | {file_size_mb:.2f} MB")

    con.close()

    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print(f"PHASE 1 COMPLETE IN {elapsed:.2f} SECONDS! ALL TARGET DATASETS MATERIALIZED.")
    print("=" * 70)

if __name__ == "__main__":
    run_pipeline()
