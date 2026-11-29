#!/usr/bin/env python3
"""
Data Quality, Star Schema & KPI Reconciliation Verification Script
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Validates:
1. Row counts and primary/foreign-key integrity in data/ecommerce.duckdb.
2. Core commercial, logistics, and review KPIs against empirical baselines.
3. Execution of all analytical verification queries in sql/09_kpi_verification.sql.
4. Presence of key analyst deliverables (dashboards, docs, QA workbook).
"""

from pathlib import Path
import duckdb


ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ecommerce.duckdb"

EXPECTED_ROWS = {
    "fact_orders": 99441,
    "fact_order_items": 112650,
    "dim_customers": 96096,
    "dim_dates": 1096,
    "dim_products": 32951,
    "dim_sellers": 3095,
}


def main() -> None:
    assert DB.exists(), f"Missing DuckDB database: {DB}"
    con = duckdb.connect(str(DB), read_only=True)
    try:
        for table, expected in EXPECTED_ROWS.items():
            actual = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert actual == expected, (table, expected, actual)
            print(f"PASS {table}: {actual:,} rows")

        delivered, gross, aov = con.execute("""
            SELECT COUNT(*), SUM(total_order_value), SUM(total_order_value) / COUNT(*)
            FROM fact_orders WHERE order_status = 'delivered'
        """).fetchone()
        gross, aov = float(gross), float(aov)
        assert delivered == 96478 and abs(gross - 15419773.75) < 0.01 and abs(aov - 159.82683876) < 1e-6
        print(f"PASS delivered sales: {delivered:,}; GOV BRL {gross:,.2f}; AOV BRL {aov:,.2f}")

        eligible, late, missing = con.execute("""
            SELECT
              COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL),
              COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL
                AND CAST(order_delivered_customer_date AS DATE) > CAST(order_estimated_delivery_date AS DATE)),
              COUNT(*) FILTER (WHERE order_delivered_customer_date IS NULL)
            FROM fact_orders WHERE order_status = 'delivered'
        """).fetchone()
        assert (eligible, late, missing) == (96470, 6534, 8)
        print(f"PASS delivery timeliness: {late:,}/{eligible:,} late; {missing} missing actual timestamps")

        all_orders, canceled, unavailable = con.execute("""
            SELECT COUNT(*), COUNT(*) FILTER (WHERE order_status = 'canceled'),
                   COUNT(*) FILTER (WHERE order_status = 'unavailable')
            FROM fact_orders
        """).fetchone()
        assert (all_orders, canceled, unavailable) == (99441, 625, 609)
        assert abs(100.0 * canceled / all_orders - 0.6285133898) < 1e-8
        print("PASS order status and cancellation cohort")

        itemless = con.execute("""
            SELECT COUNT(*) FROM fact_orders o
            LEFT JOIN (SELECT DISTINCT order_id FROM fact_order_items) i USING (order_id)
            WHERE i.order_id IS NULL
        """).fetchone()[0]
        assert itemless == 775
        print("PASS itemless orders: 775")

        keys = {
            "fact_orders.order_id": "SELECT COUNT(*) = COUNT(DISTINCT order_id) FROM fact_orders",
            "fact_order_items composite key": "SELECT COUNT(*) = COUNT(DISTINCT (order_id, order_item_id)) FROM fact_order_items",
            "dim_customers.customer_unique_id": "SELECT COUNT(*) = COUNT(DISTINCT customer_unique_id) FROM dim_customers",
            "dim_dates.date_id": "SELECT COUNT(*) = COUNT(DISTINCT date_id) FROM dim_dates",
            "dim_products.product_id": "SELECT COUNT(*) = COUNT(DISTINCT product_id) FROM dim_products",
            "dim_sellers.seller_id": "SELECT COUNT(*) = COUNT(DISTINCT seller_id) FROM dim_sellers",
        }
        for label, query in keys.items():
            assert con.execute(query).fetchone()[0], label
            print(f"PASS unique key {label}")

        fk_checks = [
            ("orders to customers", "SELECT COUNT(*) FROM fact_orders f LEFT JOIN dim_customers d USING(customer_unique_id) WHERE d.customer_unique_id IS NULL"),
            ("orders to dates", "SELECT COUNT(*) FROM fact_orders f LEFT JOIN dim_dates d ON f.order_date_id = d.date_id WHERE d.date_id IS NULL"),
            ("items to orders", "SELECT COUNT(*) FROM fact_order_items f LEFT JOIN fact_orders d USING(order_id) WHERE d.order_id IS NULL"),
            ("items to customers", "SELECT COUNT(*) FROM fact_order_items f LEFT JOIN dim_customers d USING(customer_unique_id) WHERE d.customer_unique_id IS NULL"),
            ("items to dates", "SELECT COUNT(*) FROM fact_order_items f LEFT JOIN dim_dates d ON f.order_date_id = d.date_id WHERE d.date_id IS NULL"),
            ("items to products", "SELECT COUNT(*) FROM fact_order_items f LEFT JOIN dim_products d USING(product_id) WHERE d.product_id IS NULL"),
            ("items to sellers", "SELECT COUNT(*) FROM fact_order_items f LEFT JOIN dim_sellers d USING(seller_id) WHERE d.seller_id IS NULL"),
        ]
        for label, query in fk_checks:
            unmatched = con.execute(query).fetchone()[0]
            assert unmatched == 0, (label, unmatched)
            print(f"PASS foreign key {label}: 0 unmatched")

        top_month = con.execute("""
            SELECT STRFTIME(CAST(DATE_TRUNC('month', CAST(order_date_id AS DATE)) AS DATE), '%Y-%m'),
                   SUM(total_order_value)
            FROM fact_orders WHERE order_status = 'delivered'
            GROUP BY 1 ORDER BY 2 DESC LIMIT 1
        """).fetchone()
        assert top_month[0] == "2017-11" and abs(float(top_month[1]) - 1153364.20) < 0.01
        top_category = con.execute("""
            SELECT p.product_category_name_en, SUM(i.item_total_value) value
            FROM fact_order_items i JOIN fact_orders o USING(order_id)
            JOIN dim_products p USING(product_id)
            WHERE o.order_status = 'delivered'
            GROUP BY 1 ORDER BY 2 DESC LIMIT 1
        """).fetchone()
        assert top_category[0] == "health_beauty" and abs(float(top_category[1]) - 1412089.53) < 0.01
        top_seller = con.execute("""
            SELECT i.seller_id, SUM(i.item_total_value) value
            FROM fact_order_items i JOIN fact_orders o USING(order_id)
            WHERE o.order_status = 'delivered'
            GROUP BY 1 ORDER BY 2 DESC LIMIT 1
        """).fetchone()
        assert top_seller[0] == "4869f7a5dfa277a7dca6462dcf3b52b2" and abs(float(top_seller[1]) - 247007.06) < 0.01
        print("PASS peak month, leading category, and leading seller insights")

        sql_path = ROOT / "sql" / "09_kpi_verification.sql"
        sql = sql_path.read_text(encoding="utf-8")
        sql = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
        statements = [part.strip() for part in sql.split(";") if part.strip()]
        for n, statement in enumerate(statements, 1):
            con.execute(statement).fetchall()
            print(f"PASS SQL query {n}")
    finally:
        con.close()

    required_deliverables = [
        "README.md",
        "dashboard/Olist_Commerce_Intelligence_Dashboard.html",
        "docs/architecture.md",
        "docs/business_insights.md",
        "docs/data_dictionary.md",
        "powerbi/Ecommerce_Intelligence.pbip",
        "reports/Olist_KPI_Definitions_and_QA.xlsx",
        "sql/09_kpi_verification.sql",
    ]
    for relative in required_deliverables:
        path = ROOT / relative
        assert path.is_file() and path.stat().st_size > 0, f"Missing/empty deliverable: {relative}"
        print(f"PASS file {relative}")
    print("DATA QA VERIFICATION COMPLETE")


if __name__ == "__main__":
    main()
