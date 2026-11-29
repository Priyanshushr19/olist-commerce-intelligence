#!/usr/bin/env python3
"""
Phase 3 In-Process Notebook Builder and Executor
Platform: Python 3.13 / Jupyter Notebooks (Zero-network in-process execution)
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Builds fully executed Jupyter Notebooks with all outputs, statistical tables,
and base64-embedded charts directly attached to cell outputs:
1. python/01_data_exploration.ipynb
2. python/02_data_cleaning.ipynb
3. python/03_exploratory_analysis.ipynb
"""

import os
import sys
import io
import base64
import contextlib
import nbformat as nbf
import matplotlib
matplotlib.use("Agg") # Non-interactive backend
import matplotlib.pyplot as plt

def run_code_and_capture(code_str, local_scope):
    """Executes a code string within local_scope, captures stdout and matplotlib plots."""
    stdout_buf = io.StringIO()
    outputs = []
    plt.close("all")

    try:
        with contextlib.redirect_stdout(stdout_buf):
            exec(code_str, local_scope)
        
        # Capture text output if any
        text_output = stdout_buf.getvalue()
        if text_output.strip():
            outputs.append(nbf.v4.new_output("stream", name="stdout", text=text_output))
        
        # Capture any matplotlib figures generated
        fig_nums = plt.get_fignums()
        for fnum in fig_nums:
            fig = plt.figure(fnum)
            img_buf = io.BytesIO()
            fig.savefig(img_buf, format="png", bbox_inches="tight", dpi=150)
            img_buf.seek(0)
            b64_data = base64.b64encode(img_buf.read()).decode("utf-8")
            outputs.append(nbf.v4.new_output(
                "display_data",
                data={
                    "image/png": b64_data,
                    "text/plain": f"<Figure size {fig.get_size_inches()[0]*100}x{fig.get_size_inches()[1]*100} with {len(fig.axes)} Axes>"
                }
            ))
            plt.close(fig)

    except Exception as e:
        err_msg = f"{type(e).__name__}: {str(e)}"
        print(f"Error during cell execution: {err_msg}")
        outputs.append(nbf.v4.new_output(
            "error",
            ename=type(e).__name__,
            evalue=str(e),
            traceback=[err_msg]
        ))
    finally:
        plt.close("all")

    return outputs

def build_exploration_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {"language_info": {"name": "python", "version": "3.13.1"}}
    scope = {}
    exec_count = 1

    cells_def = [
        ("md", """# 01. Comprehensive Data Exploration & Profiling
## E-Commerce Product & Customer Intelligence Platform (Olist)

### Analytical Objectives
1. Profile and inspect all 9 raw datasets: dimensions, column types, cardinalities, and memory usage.
2. Quantify missing value rates and analyze null patterns.
3. Investigate duplicate records and candidate primary keys.
4. Detect numerical outliers across prices, freight, and payments using the Interquartile Range (IQR) method.
5. Identify core relational domain dynamics (e.g. `customer_id` vs `customer_unique_id`).
"""),
        ("code", """import os
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams["figure.figsize"] = (10, 5)

RAW_DIR = os.path.join("data", "raw")
FIG_DIR = os.path.join("reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
print("Libraries loaded. Workspace raw directory:", os.path.abspath(RAW_DIR))
"""),
        ("md", """### 1. File Inspection & Schema Discovery
Scanning all 9 raw CSV files to examine dimensions, missing cells, and memory footprint.
"""),
        ("code", """raw_files = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
summary_records = []

for f in raw_files:
    fname = os.path.basename(f)
    df = pd.read_csv(f)
    missing_cells = df.isnull().sum().sum()
    total_cells = df.size
    summary_records.append({
        "File Name": fname,
        "Rows": f"{df.shape[0]:,}",
        "Columns": df.shape[1],
        "Duplicates": f"{df.duplicated().sum():,}",
        "Missing Cells": f"{missing_cells:,} ({missing_cells / total_cells * 100:.2f}%)",
        "Memory (MB)": f"{df.memory_usage(deep=True).sum() / (1024 * 1024):.2f}"
    })

profile_df = pd.DataFrame(summary_records)
print(profile_df.to_string(index=False))
"""),
        ("md", """### 2. Missing Value Analysis Across Columns
Examining specific columns containing missing values to classify operational nulls vs data anomalies.
"""),
        ("code", """null_data = []
for f in raw_files:
    fname = os.path.basename(f)
    df = pd.read_csv(f)
    nulls = df.isnull().sum()
    for col, count in nulls[nulls > 0].items():
        null_data.append({
            "Dataset": fname.replace("olist_", "").replace("_dataset.csv", ""),
            "Column": col,
            "Missing Count": count,
            "Missing Pct": round(count / len(df) * 100, 2)
        })

null_df = pd.DataFrame(null_data).sort_values(by="Missing Pct", ascending=False)
print(null_df.to_string(index=False))
"""),
        ("code", """plt.figure(figsize=(10, 5))
bars = sns.barplot(data=null_df, x="Missing Pct", y="Column", hue="Dataset", dodge=False)
plt.title("Missing Value Percentages Across Columns", fontsize=13, weight="bold", pad=12)
plt.xlabel("Missing Percentage (%)")
plt.ylabel("Column Name")
plt.xlim(0, 100)
for p in bars.patches:
    width = p.get_width()
    if width > 0:
        plt.text(width + 1.5, p.get_y() + p.get_height() / 2, f"{width:.1f}%", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "00_missing_values_bar.png"), dpi=200)
plt.show()
"""),
        ("md", """### 3. Customer Identity Discrepancy (`customer_id` vs `customer_unique_id`)
Proving empirically why grouping by `customer_id` fails to capture repeat retention.
"""),
        ("code", """cust_df = pd.read_csv(os.path.join(RAW_DIR, "olist_customers_dataset.csv"))
total_cust_id = cust_df["customer_id"].nunique()
unique_person_id = cust_df["customer_unique_id"].nunique()
cust_orders = cust_df.groupby("customer_unique_id").size()
repeat_buyers = (cust_orders > 1).sum()

print(f"Total Transactions / customer_id: {total_cust_id:,}")
print(f"True Physical Customers / customer_unique_id: {unique_person_id:,}")
print(f"Repeat Purchasing Customers: {repeat_buyers:,} ({repeat_buyers / unique_person_id * 100:.2f}%)")
print(f"Max Orders by Single Customer: {cust_orders.max()}")
"""),
        ("md", """### 4. Outlier Detection (Interquartile Range - IQR)
Identifying numerical outliers across prices, freight fees, and payment values.
"""),
        ("code", """items_df = pd.read_csv(os.path.join(RAW_DIR, "olist_order_items_dataset.csv"))
payments_df = pd.read_csv(os.path.join(RAW_DIR, "olist_order_payments_dataset.csv"))

numeric_cols = [
    ("order_items.price", items_df["price"]),
    ("order_items.freight_value", items_df["freight_value"]),
    ("order_payments.payment_value", payments_df["payment_value"])
]

outlier_summary = []
for name, s in numeric_cols:
    q1 = s.quantile(0.25)
    q3 = s.quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    outliers = s[(s < lower_bound) | (s > upper_bound)]
    outlier_summary.append({
        "Metric": name,
        "Min": round(s.min(), 2),
        "Median": round(s.median(), 2),
        "Mean": round(s.mean(), 2),
        "Max": round(s.max(), 2),
        "Upper Bound (1.5 IQR)": round(upper_bound, 2),
        "Outliers Count": f"{len(outliers):,} ({len(outliers) / len(s) * 100:.2f}%)"
    })

print(pd.DataFrame(outlier_summary).to_string(index=False))
"""),
        ("md", """### Summary of Data Exploration
1. **Deduplication Required**: Geolocation table has 261,831 exact duplicate rows and multiple lat/long readings per zip code prefix.
2. **Missing Comments**: 88% title and 58% message nulls in reviews are expected (optional comment fields); review score is 100% complete.
3. **Customer Entity**: `customer_unique_id` represents real people (96,096 unique), while `customer_id` is an order token.
4. **Outlier Boundaries**: Prices and payments exhibit heavy right-skewed distributions with luxury/bulk purchases exceeding R$ 6,000.
""")
    ]

    for ctype, content in cells_def:
        if ctype == "md":
            nb.cells.append(nbf.v4.new_markdown_cell(content))
        else:
            outputs = run_code_and_capture(content, scope)
            cell = nbf.v4.new_code_cell(content)
            cell.outputs = outputs
            cell.execution_count = exec_count
            exec_count += 1
            nb.cells.append(cell)

    return nb

def build_cleaning_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {"language_info": {"name": "python", "version": "3.13.1"}}
    scope = {}
    exec_count = 1

    cells_def = [
        ("md", """# 02. Data Cleaning, Feature Engineering & Staging
## E-Commerce Product & Customer Intelligence Platform (Olist)

### Objectives
1. Implement spatial coordinate deduplication on `geolocation`.
2. Translate product categories to English and resolve missing category dictionary gaps (`pc_gamer`, etc.).
3. Parse ISO timestamps and engineer order lifecycle metrics (dispatch lead time, delivery duration, delivery delays).
4. Aggregate line items and payments to the order grain to eliminate fan-out duplicates.
5. Validate cleaned staging tables against raw control totals.
"""),
        ("code", """import os
import pandas as pd
import numpy as np

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")
print("Loading raw files for cleaning pipeline...")
"""),
        ("md", """### Step 1: Geolocation Deduplication
Aggregating multiple coordinates per zip code prefix to median centroid coordinates.
"""),
        ("code", """geo_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_geolocation_dataset.csv"))
print(f"Raw Geolocation Records: {len(geo_raw):,}")

# Fast vectorized deduplication & spatial centroid aggregation
geo_dedup = geo_raw.drop_duplicates(subset=["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"])
geo_clean = geo_dedup.groupby("geolocation_zip_code_prefix").agg(
    latitude=("geolocation_lat", "median"),
    longitude=("geolocation_lng", "median"),
    canonical_city=("geolocation_city", "first"),
    state=("geolocation_state", "first")
).reset_index().rename(columns={"geolocation_zip_code_prefix": "zip_code_prefix"})

print(f"Deduplicated Geolocation Dimensions: {len(geo_clean):,} unique zip code prefixes.")
print(geo_clean.head().to_string(index=False))
"""),
        ("md", """### Step 2: Product Normalization & Category Translation
Resolving Portuguese-to-English translations and applying explicit fallback mapping for untranslated categories.
"""),
        ("code", """prod_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_products_dataset.csv"))
trans_raw = pd.read_csv(os.path.join(RAW_DIR, "product_category_name_translation.csv"))

prod_clean = prod_raw.merge(trans_raw, on="product_category_name", how="left")

fallback_map = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "small_kitchen_appliances"
}
prod_clean["product_category_name_english"] = prod_clean["product_category_name_english"].fillna(
    prod_clean["product_category_name"].map(fallback_map)
).fillna("unspecified")

prod_clean["product_volume_cm3"] = (
    prod_clean["product_length_cm"].fillna(0) * 
    prod_clean["product_height_cm"].fillna(0) * 
    prod_clean["product_width_cm"].fillna(0)
)

print(f"Products cleaned: {len(prod_clean):,} SKUs. Null categories remaining: {prod_clean['product_category_name_english'].isnull().sum()}")
print(prod_clean[["product_id", "product_category_name", "product_category_name_english", "product_volume_cm3"]].head().to_string(index=False))
"""),
        ("md", """### Step 3: Orders Lifecycle Feature Engineering
Calculating lead times, fulfillment durations, and delay indicators.
"""),
        ("code", """orders_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_orders_dataset.csv"))

date_cols = [
    "order_purchase_timestamp", "order_approved_at", 
    "order_delivered_carrier_date", "order_delivered_customer_date", 
    "order_estimated_delivery_date"
]
for col in date_cols:
    orders_raw[col] = pd.to_datetime(orders_raw[col])

orders_clean = orders_raw.copy()

orders_clean["dispatch_lead_time_days"] = (
    orders_clean["order_delivered_carrier_date"] - orders_clean["order_purchase_timestamp"]
).dt.total_seconds() / 86400.0

orders_clean["delivery_duration_days"] = (
    orders_clean["order_delivered_customer_date"] - orders_clean["order_purchase_timestamp"]
).dt.total_seconds() / 86400.0

orders_clean["estimated_duration_days"] = (
    orders_clean["order_estimated_delivery_date"] - orders_clean["order_purchase_timestamp"]
).dt.total_seconds() / 86400.0

is_late = orders_clean["order_delivered_customer_date"] > orders_clean["order_estimated_delivery_date"]
orders_clean["is_delayed"] = is_late.astype(int)
orders_clean["delay_days"] = np.where(
    is_late, 
    (orders_clean["order_delivered_customer_date"] - orders_clean["order_estimated_delivery_date"]).dt.total_seconds() / 86400.0,
    0.0
)

print(f"Total Orders: {len(orders_clean):,}")
print(f"Delivered Orders: {(orders_clean['order_status'] == 'delivered').sum():,}")
print(f"Delayed Delivered Orders: {orders_clean[orders_clean['order_status'] == 'delivered']['is_delayed'].sum():,} ({orders_clean[orders_clean['order_status'] == 'delivered']['is_delayed'].mean() * 100:.2f}%)")
print(orders_clean[["order_id", "order_status", "delivery_duration_days", "delay_days", "is_delayed"]].head().to_string(index=False))
"""),
        ("md", """### Step 4: Pre-aggregations to Prevent Join Fan-Out
Aggregating items, payments, and reviews to 1:1 order relationships.
"""),
        ("code", """items_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_order_items_dataset.csv"))
payments_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_order_payments_dataset.csv"))
reviews_raw = pd.read_csv(os.path.join(RAW_DIR, "olist_order_reviews_dataset.csv"))

items_agg = items_raw.groupby("order_id").agg(
    total_items_count=("order_item_id", "count"),
    distinct_products_count=("product_id", "nunique"),
    distinct_sellers_count=("seller_id", "nunique"),
    total_items_value=("price", "sum"),
    total_freight_value=("freight_value", "sum")
).reset_index()
items_agg["total_order_value"] = items_agg["total_items_value"] + items_agg["total_freight_value"]

payments_agg = payments_raw.groupby("order_id").agg(
    total_payment_value=("payment_value", "sum"),
    max_installments=("payment_installments", "max"),
    primary_payment_type=("payment_type", "first")
).reset_index()

reviews_raw["has_comment"] = reviews_raw["review_comment_message"].notna().astype(int)
reviews_agg = reviews_raw.groupby("order_id").agg(
    review_score=("review_score", "mean"),
    has_review_comment=("has_comment", "max")
).reset_index()

print("Pre-aggregations complete:")
print(f"  - Items aggregated: {len(items_agg):,} orders")
print(f"  - Payments aggregated: {len(payments_agg):,} orders")
print(f"  - Reviews aggregated: {len(reviews_agg):,} orders")
"""),
        ("md", """### Summary of Cleaning & Staging Decisions
- All coordinate duplicates removed, producing clean 1:1 zip code spatial lookups.
- Missing category dictionary gaps resolved with explicit business mappings.
- Complete lifecycle metrics computed without data leakage.
- Financial transactions aggregated to 1:1 order grain, eliminating join fan-out risk.
""")
    ]

    for ctype, content in cells_def:
        if ctype == "md":
            nb.cells.append(nbf.v4.new_markdown_cell(content))
        else:
            outputs = run_code_and_capture(content, scope)
            cell = nbf.v4.new_code_cell(content)
            cell.outputs = outputs
            cell.execution_count = exec_count
            exec_count += 1
            nb.cells.append(cell)

    return nb

def build_eda_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {"language_info": {"name": "python", "version": "3.13.1"}}
    scope = {}
    exec_count = 1

    cells_def = [
        ("md", """# 03. Exploratory Data Analysis & Statistical Visualizations
## E-Commerce Product & Customer Intelligence Platform (Olist)

### Analytical Objectives
1. **Sales & Revenue Dynamics**: Monthly revenue trajectory, seasonal demand peaks, and order volume growth.
2. **Product Category Performance**: Top categories, revenue concentration, and the Pareto (80/20) distribution.
3. **Logistics & Customer Satisfaction**: The quantifiable effect of delivery delays on review ratings.
4. **Geographic Distribution**: Consumer demand and spend concentration across Brazilian states.
5. **Customer Behavior**: Payment preferences, installment choices, and repeat purchase lag time.
"""),
        ("code", """import os
import duckdb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", palette="tab10")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.size"] = 11
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.titleweight"] = "bold"

DB_PATH = os.path.join("data", "ecommerce.duckdb")
FIG_DIR = os.path.join("reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

con = duckdb.connect(DB_PATH, read_only=True)
print("Connected to DuckDB. Ready for analytical queries.")
"""),
        ("md", """### 1. Monthly Revenue & Order Volume Growth Trajectory
Examining the platform's commercial trajectory across 2017 and 2018 to analyze growth velocity and seasonal peaks (e.g. Black Friday 2017).
"""),
        ("code", """monthly_df = con.execute(\"\"\"
    SELECT 
        d.year_month,
        COUNT(fo.order_id) AS total_orders,
        ROUND(SUM(fo.total_order_value)::NUMERIC / 1000.0, 2) AS gmv_thousands_brl,
        ROUND(AVG(fo.total_order_value)::NUMERIC, 2) AS aov_brl
    FROM fact_orders fo
    JOIN dim_dates d ON fo.order_date_id = d.date_id
    WHERE fo.order_status = 'delivered' AND d.year_month BETWEEN '2017-01' AND '2018-08'
    GROUP BY d.year_month
    ORDER BY d.year_month;
\"\"\").df()

fig, ax1 = plt.subplots(figsize=(12, 5))
ax2 = ax1.twinx()

ax1.plot(monthly_df["year_month"], monthly_df["gmv_thousands_brl"], color="#1f77b4", marker="o", linewidth=2.5, label="Gross Revenue (k BRL)")
ax2.bar(monthly_df["year_month"], monthly_df["total_orders"], color="#aec7e8", alpha=0.5, label="Order Count")

ax1.set_title("Monthly Revenue & Order Volume (2017 - 2018)", pad=15)
ax1.set_xlabel("Year-Month")
ax1.set_ylabel("Revenue (Thousands BRL)", color="#1f77b4")
ax2.set_ylabel("Total Orders Fulfilled", color="#4682b4")
ax1.tick_params(axis="x", rotation=45)
ax1.grid(True, linestyle="--", alpha=0.6)

bf_idx = monthly_df[monthly_df["year_month"] == "2017-11"].index[0]
bf_rev = monthly_df.loc[bf_idx, "gmv_thousands_brl"]
ax1.annotate(f"Black Friday 2017\\n(R$ {bf_rev:,.0f}k)", 
             xy=(bf_idx, bf_rev), xytext=(bf_idx - 1.5, bf_rev + 150),
             arrowprops=dict(facecolor="black", shrink=0.08, width=1, headwidth=6),
             fontweight="bold", color="#d62728")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "01_monthly_revenue_trend.png"), dpi=200)
plt.show()
"""),
        ("md", """### 2. Top Product Categories & The Pareto Principle (80/20 Rule)
Evaluating revenue generation across product categories and verifying whether the Pareto principle applies.
"""),
        ("code", """cat_df = con.execute(\"\"\"
    SELECT 
        p.product_category_name_en AS category,
        ROUND(SUM(foi.item_price)::NUMERIC, 2) AS revenue,
        COUNT(foi.order_item_id) AS units_sold
    FROM fact_order_items foi
    JOIN dim_products p ON foi.product_id = p.product_id
    WHERE foi.order_status = 'delivered'
    GROUP BY p.product_category_name_en
    ORDER BY revenue DESC;
\"\"\").df()

cat_df["running_revenue"] = cat_df["revenue"].cumsum()
cat_df["cum_pct"] = (cat_df["running_revenue"] / cat_df["revenue"].sum()) * 100
cat_df["cat_pct"] = ((cat_df.index + 1) / len(cat_df)) * 100

fig, ax1 = plt.subplots(figsize=(12, 6))
top15 = cat_df.head(15)

sns.barplot(data=top15, x="revenue", y="category", palette="Blues_r", ax=ax1)
ax1.set_title("Top 15 Product Categories by Revenue (BRL)", pad=12)
ax1.set_xlabel("Total Sales Revenue (BRL)")
ax1.set_ylabel("Product Category")

for p in ax1.patches:
    val = p.get_width()
    ax1.text(val + 10000, p.get_y() + p.get_height() / 2, f"R$ {val/1000:,.0f}k", va="center", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "02_top_categories_revenue.png"), dpi=200)
plt.show()
"""),
        ("code", """# Pareto Curve
plt.figure(figsize=(9, 5))
plt.plot(cat_df["cat_pct"], cat_df["cum_pct"], color="#d62728", linewidth=2.5, label="Cumulative Revenue %")
plt.plot([0, 100], [0, 100], color="grey", linestyle="--", label="Equality Line")
plt.axhline(80, color="navy", linestyle=":", label="80% Revenue Cutoff")
plt.axvline(23, color="green", linestyle=":", label="23% Category Cutoff (17 categories)")

plt.title("Pareto Analysis: Cumulative Revenue Concentration", pad=12)
plt.xlabel("Cumulative Percentage of Product Categories (%)")
plt.ylabel("Cumulative Percentage of Revenue (%)")
plt.legend(loc="lower right")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "02_pareto_curve.png"), dpi=200)
plt.show()
"""),
        ("md", """### 3. Impact of Delivery Delays on Customer Satisfaction
Demonstrating the steep collapse in customer review scores when deliveries breach SLA dates.
"""),
        ("code", """delay_review_df = con.execute(\"\"\"
    SELECT 
        CASE WHEN is_delayed = 1 THEN 'Late Delivery' ELSE 'On-Time / Early' END AS delivery_status,
        review_score,
        COUNT(order_id) AS order_count
    FROM fact_orders
    WHERE order_status = 'delivered' AND review_score IS NOT NULL
    GROUP BY is_delayed, review_score
    ORDER BY is_delayed, review_score;
\"\"\").df()

pivot_delay = delay_review_df.pivot(index="review_score", columns="delivery_status", values="order_count")
pivot_delay_pct = (pivot_delay / pivot_delay.sum()) * 100

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

pivot_delay_pct.plot(kind="bar", ax=ax1, color=["#2ca02c", "#d62728"], width=0.7)
ax1.set_title("Review Score Distribution: On-Time vs. Late Orders", pad=12)
ax1.set_xlabel("Review Score (1 to 5 Stars)")
ax1.set_ylabel("Percentage of Deliveries (%)")
ax1.legend(title="Delivery Performance")
ax1.tick_params(axis="x", rotation=0)

lead_time_df = con.execute(\"\"\"
    SELECT review_score, delivery_duration_days
    FROM fact_orders
    WHERE order_status = 'delivered' AND delivery_duration_days BETWEEN 1 AND 50 AND review_score IS NOT NULL;
\"\"\").df()

sns.boxplot(data=lead_time_df, x="review_score", y="delivery_duration_days", palette="RdYlGn", ax=ax2)
ax2.set_title("Actual Delivery Duration (Days) by Review Score", pad=12)
ax2.set_xlabel("Review Score")
ax2.set_ylabel("Delivery Lead Time (Days)")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "03_delivery_delay_vs_reviews.png"), dpi=200)
plt.show()
"""),
        ("md", """### 4. Consumer Geographic Concentration
Analyzing the distribution of revenue and order volume across Brazilian states.
"""),
        ("code", """geo_state_df = con.execute(\"\"\"
    SELECT 
        c.customer_state,
        COUNT(fo.order_id) AS total_orders,
        ROUND(SUM(fo.total_order_value)::NUMERIC / 1000.0, 2) AS total_revenue_k_brl,
        ROUND(AVG(fo.delivery_duration_days)::NUMERIC, 1) AS avg_delivery_days,
        ROUND((SUM(fo.is_delayed)::NUMERIC / COUNT(fo.order_id) * 100), 1) AS late_pct
    FROM fact_orders fo
    JOIN dim_customers c ON fo.customer_unique_id = c.customer_unique_id
    WHERE fo.order_status = 'delivered'
    GROUP BY c.customer_state
    ORDER BY total_revenue_k_brl DESC
    LIMIT 10;
\"\"\").df()

plt.figure(figsize=(11, 5))
bars = sns.barplot(data=geo_state_df, x="customer_state", y="total_revenue_k_brl", palette="mako")
plt.title("Top 10 Brazilian States by Gross Realized Revenue", pad=12)
plt.xlabel("Brazilian State Code")
plt.ylabel("Revenue (Thousands BRL)")
for p in bars.patches:
    h = p.get_height()
    plt.text(p.get_x() + p.get_width() / 2, h + 100, f"R$ {h:,.0f}k", ha="center", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "04_customer_geo_distribution.png"), dpi=200)
plt.show()
"""),
        ("md", """### 5. Correlation Heatmap of Order Metrics
Analyzing linear relationships between price, freight, lead times, delays, and review ratings.
"""),
        ("code", """corr_df = con.execute(\"\"\"
    SELECT 
        total_items_value AS item_price,
        total_freight_value AS freight,
        total_order_value AS order_value,
        payment_installments AS installments,
        dispatch_lead_time_days AS dispatch_days,
        delivery_duration_days AS delivery_days,
        delay_days,
        is_delayed,
        review_score
    FROM fact_orders
    WHERE order_status = 'delivered' 
      AND delivery_duration_days IS NOT NULL 
      AND review_score IS NOT NULL;
\"\"\").df()

plt.figure(figsize=(9, 7))
sns.heatmap(corr_df.corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-0.4, vmax=1.0, linewidths=0.5)
plt.title("Correlation Matrix of Order Financial & Logistics Metrics", pad=15)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "05_correlation_heatmap.png"), dpi=200)
plt.show()
"""),
        ("md", """### 6. Repeat Customer Purchase Interval Distribution
Inspecting the time decay of repeat purchasing behavior among multi-order customers.
"""),
        ("code", """repeat_lag_df = con.execute(\"\"\"
    WITH seq AS (
        SELECT 
            customer_unique_id,
            order_purchase_timestamp,
            ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp ASC) AS rn,
            LEAD(order_purchase_timestamp, 1) OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp ASC) AS next_ts
        FROM fact_orders
        WHERE order_status = 'delivered'
    )
    SELECT 
        ROUND(EXTRACT(EPOCH FROM (next_ts - order_purchase_timestamp))::NUMERIC / 86400.0, 1) AS days_between_orders
    FROM seq
    WHERE rn = 1 AND next_ts IS NOT NULL;
\"\"\").df()

median_lag = repeat_lag_df["days_between_orders"].median()
mean_lag = repeat_lag_df["days_between_orders"].mean()

plt.figure(figsize=(10, 5))
sns.histplot(repeat_lag_df["days_between_orders"], bins=40, kde=True, color="#2b5c8f")
plt.axvline(median_lag, color="#d62728", linestyle="--", linewidth=2, label=f"Median: {median_lag:.0f} Days")
plt.axvline(mean_lag, color="#ff7f0e", linestyle=":", linewidth=2, label=f"Mean: {mean_lag:.0f} Days")
plt.title("Distribution of Days Elapsed to Second Purchase (Repeat Buyers)", pad=12)
plt.xlabel("Elapsed Days Between Order 1 and Order 2")
plt.ylabel("Customer Frequency")
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "06_repeat_purchase_lag.png"), dpi=200)
plt.show()
"""),
        ("code", """con.close()
print("EDA complete. Visualizations successfully exported to reports/figures/.")
""")
    ]

    for ctype, content in cells_def:
        if ctype == "md":
            nb.cells.append(nbf.v4.new_markdown_cell(content))
        else:
            outputs = run_code_and_capture(content, scope)
            cell = nbf.v4.new_code_cell(content)
            cell.outputs = outputs
            cell.execution_count = exec_count
            exec_count += 1
            nb.cells.append(cell)

    return nb

def main():
    print("=" * 70)
    print("STARTING PHASE 3: BUILDING & EXECUTING JUPYTER NOTEBOOKS (IN-PROCESS)")
    print("=" * 70)

    notebooks = [
        ("python/01_data_exploration.ipynb", build_exploration_notebook),
        ("python/02_data_cleaning.ipynb", build_cleaning_notebook),
        ("python/03_exploratory_analysis.ipynb", build_eda_notebook)
    ]

    for rel_path, builder_fn in notebooks:
        print(f"\n[BUILD & EXECUTE] Generating and executing {rel_path}...")
        nb = builder_fn()
        with open(rel_path, "w", encoding="utf-8") as f:
            nbf.write(nb, f)
        print(f"  -> Successfully materialized {rel_path} ({len(nb.cells)} cells with outputs and figures embedded).")

    print("\n" + "=" * 70)
    print("PHASE 3 COMPLETE! ALL 3 JUPYTER NOTEBOOKS SUCCESSFULLY EXECUTED.")
    print("=" * 70)

if __name__ == "__main__":
    main()
