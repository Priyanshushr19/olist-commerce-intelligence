#!/usr/bin/env python3
"""
Phase 2 Advanced SQL Analysis Execution Harness
Platform: PostgreSQL-compatible DuckDB Engine
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Executes all 28 advanced SQL business queries, asserts execution success,
benchmarks latency, and formats empirical results.
"""

import os
import time
import duckdb
import pandas as pd

def run_queries():
    db_path = os.path.join("data", "ecommerce.duckdb")
    con = duckdb.connect(db_path)
    con.execute("PRAGMA threads=4;")

    sql_files = [
        ("05_business_analysis.sql", "sql/05_business_analysis.sql"),
        ("06_customer_segmentation.sql", "sql/06_customer_segmentation.sql"),
        ("07_cohort_analysis.sql", "sql/07_cohort_analysis.sql"),
        ("08_advanced_analytics.sql", "sql/08_advanced_analytics.sql")
    ]

    print("=" * 80)
    print("STARTING PHASE 2: EXECUTING 28 ADVANCED SQL BUSINESS QUERIES")
    print("=" * 80)

    total_queries = 0
    passed_queries = 0
    results_summary = {}

    for file_name, file_path in sql_files:
        print(f"\n--- Executing {file_name} ---")
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Split on comments that begin with '-- QUERY ' or split by double newline blocks with SELECT/WITH
        raw_blocks = content.split("-- ============================================================================")
        queries = []
        current_title = ""

        for block in raw_blocks:
            lines = [l for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            
            # Extract query title/comment if present
            title_lines = [l for l in lines if l.startswith("-- QUERY") or l.startswith("-- Business Question:")]
            title = " ".join([l.replace("--", "").strip() for l in title_lines]) if title_lines else f"Query in {file_name}"

            # Strip comments and get executable SQL
            sql_lines = [l for l in lines if not l.strip().startswith("--")]
            sql_text = "\n".join(sql_lines).strip()
            if sql_text and ("SELECT" in sql_text.upper() or "WITH" in sql_text.upper()):
                queries.append((title, sql_text))

        for q_title, q_sql in queries:
            total_queries += 1
            t0 = time.time()
            try:
                # Remove trailing semicolons if any for clean execution
                cleaned_sql = q_sql.rstrip(";")
                df = con.execute(cleaned_sql).df()
                elapsed = time.time() - t0
                passed_queries += 1
                q_id = f"Q{total_queries}"
                results_summary[q_id] = {
                    "title": q_title,
                    "rows": len(df),
                    "elapsed_sec": round(elapsed, 3),
                    "sample": df.head(3)
                }
                print(f"  [{q_id}] {q_title[:65]}... -> PASSED ({len(df)} rows, {elapsed:.3f}s)")
            except Exception as e:
                print(f"  [Q{total_queries}] ERROR in query: {q_title}")
                print(f"      Error details: {e}")

    con.close()

    print("\n" + "=" * 80)
    print(f"PHASE 2 SUMMARY: {passed_queries}/{total_queries} QUERIES EXECUTED SUCCESSFULLY!")
    print("=" * 80)

    return results_summary

if __name__ == "__main__":
    run_queries()
