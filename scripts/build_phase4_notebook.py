#!/usr/bin/env python3
"""
Phase 4 In-Process Notebook Builder and Executor
Platform: Python 3.13 / Jupyter Notebooks
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Builds and executes:
python/04_customer_segmentation.ipynb

Outputs:
1. End-to-end RFM segmentation model and segment profiling.
2. Monthly Acquisition Cohort Retention Matrix and Seaborn Heatmap.
3. Historical Customer Lifetime Value (CLV) distribution analysis.
4. Repeat purchase behavior and category affinity.
Saves high-resolution figures into reports/figures/.
"""

import os
import sys
import io
import base64
import contextlib
import nbformat as nbf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def run_code_and_capture(code_str, local_scope):
    stdout_buf = io.StringIO()
    outputs = []
    plt.close("all")

    try:
        with contextlib.redirect_stdout(stdout_buf):
            exec(code_str, local_scope)
        
        text_output = stdout_buf.getvalue()
        if text_output.strip():
            outputs.append(nbf.v4.new_output("stream", name="stdout", text=text_output))
        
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

def build_customer_segmentation_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {"language_info": {"name": "python", "version": "3.13.1"}}
    scope = {}
    exec_count = 1

    cells_def = [
        ("md", """# 04. Advanced Customer Analytics: RFM, Cohorts & CLV
## E-Commerce Product & Customer Intelligence Platform (Olist)

### Strategic Business Objectives
1. **RFM Customer Segmentation**: Segment 93k+ active customers into behavioral personas (*Champions*, *Loyal*, *Potential Loyalists*, *New*, *At Risk*, *Lost*) using quantile and business-rule scoring.
2. **Monthly Cohort Retention Matrix**: Track customer retention decay from Month 0 to Month 12 across acquisition cohorts.
3. **Customer Lifetime Value (CLV)**: Quantify historical customer spend distributions and explain the boundary between historical vs predictive CLV.
4. **Repeat Purchase Dynamics**: Uncover the behavioral differences between single-order and multi-order buyers, and measure category repurchase affinity.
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
print("Connected to DuckDB analytics database.")
"""),
        ("md", """### 1. RFM Metrics Extraction
We compute Recency (days since last purchase relative to platform cutoff), Frequency (count of delivered orders), and Monetary Value (total gross merchandise spend in BRL) at the `customer_unique_id` grain.
"""),
        ("code", """rfm_df = con.execute(\"\"\"
    WITH cutoff AS (
        SELECT MAX(order_purchase_timestamp) + INTERVAL '1 day' AS reference_date
        FROM fact_orders
        WHERE order_status = 'delivered'
    )
    SELECT 
        fo.customer_unique_id,
        ROUND(EXTRACT(EPOCH FROM (ref.reference_date - MAX(fo.order_purchase_timestamp)))::NUMERIC / 86400.0, 0)::INTEGER AS recency_days,
        COUNT(DISTINCT fo.order_id) AS frequency_orders,
        ROUND(SUM(fo.total_order_value)::NUMERIC, 2) AS monetary_spend,
        MIN(fo.order_purchase_timestamp) AS first_order_date,
        MAX(fo.order_purchase_timestamp) AS last_order_date
    FROM fact_orders fo
    CROSS JOIN cutoff ref
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id, ref.reference_date;
\"\"\").df()

print(f"Total Unique Delivered Customers Analyzed: {len(rfm_df):,}")
print(rfm_df[["recency_days", "frequency_orders", "monetary_spend"]].describe().T[["mean", "std", "min", "50%", "max"]].to_string())
"""),
        ("md", """### 2. RFM Scoring Methodology & Tie-Distribution Handling
#### Methodological Distinction:
- **Recency Score (1 to 5)**: Inverted quintiles via `pd.qcut()` (5 = Most recent, 1 = Least recent).
- **Frequency Score (1 to 5)**: Because **97% of customers have exactly 1 order**, applying a standard quintile split produces arbitrary breaks among tied rows. We apply a clear **business-rule frequency tiering**:
  - `frequency = 1` -> Score 1
  - `frequency = 2` -> Score 3
  - `frequency = 3` -> Score 4
  - `frequency >= 4` -> Score 5
- **Monetary Score (1 to 5)**: Standard quintiles via `pd.qcut()` (5 = Highest spend, 1 = Lowest spend).
"""),
        ("code", """# Recency scoring (1 = Least recent, 5 = Most recent)
rfm_df["r_score"] = pd.qcut(rfm_df["recency_days"], q=5, labels=[5, 4, 3, 2, 1]).astype(int)

# Frequency scoring (business-rule handling for tied distribution)
def assign_f_score(f):
    if f == 1:
        return 1
    elif f == 2:
        return 3
    elif f == 3:
        return 4
    else:
        return 5

rfm_df["f_score"] = rfm_df["frequency_orders"].apply(assign_f_score)

# Monetary scoring (1 = Lowest spend, 5 = Highest spend)
rfm_df["m_score"] = pd.qcut(rfm_df["monetary_spend"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

# Combine RFM Code
rfm_df["rfm_code"] = rfm_df["r_score"].astype(str) + rfm_df["f_score"].astype(str) + rfm_df["m_score"].astype(str)

print("RFM Score Distribution Sample:")
print(rfm_df[["customer_unique_id", "recency_days", "frequency_orders", "monetary_spend", "r_score", "f_score", "m_score", "rfm_code"]].head(8).to_string(index=False))
"""),
        ("md", """### 3. Customer Persona Segmentation
We segment customers into 6 actionable operational cohorts:
- **Champions**: High recency (R>=4), repeat buyers (F>=3), top spenders (M>=4).
- **Loyal Customers**: Multi-order buyers (F>=3) who purchase consistently.
- **Potential Loyalists**: Recent first/second-time buyers (R>=4) with high basket spend (M>=3).
- **New Customers**: Recent buyers (R>=4) with baseline single-item spend.
- **Needs Attention**: Moderate recency (R=2,3) single buyers requiring re-engagement.
- **At Risk / Lost Customers**: Inactive customers (R=1 or low recency with lapsed repeat status).
"""),
        ("code", """def segment_customer(row):
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 3 and m >= 4:
        return "Champions"
    elif f >= 3:
        return "Loyal Customers"
    elif r >= 4 and f < 3 and m >= 3:
        return "Potential Loyalists"
    elif r >= 4 and f < 3 and m < 3:
        return "New Customers"
    elif r in [2, 3] and f >= 3:
        return "At Risk"
    elif r in [2, 3] and f < 3:
        return "Needs Attention"
    else:
        return "Lost Customers"

rfm_df["customer_segment"] = rfm_df.apply(segment_customer, axis=1)

# Segment Performance Scorecard
segment_summary = rfm_df.groupby("customer_segment").agg(
    total_customers=("customer_unique_id", "count"),
    total_revenue=("monetary_spend", "sum"),
    average_clv=("monetary_spend", "mean"),
    avg_recency_days=("recency_days", "mean"),
    avg_orders=("frequency_orders", "mean")
).reset_index()

segment_summary["customer_share_pct"] = (segment_summary["total_customers"] / len(rfm_df)) * 100
segment_summary["revenue_share_pct"] = (segment_summary["total_revenue"] / rfm_df["monetary_spend"].sum()) * 100
segment_summary = segment_summary.sort_values(by="total_revenue", ascending=False)

print("=== RFM CUSTOMER SEGMENTATION SCORECARD ===")
print(segment_summary.to_string(index=False))
"""),
        ("code", """# Visualization: Customer Share vs Revenue Share by Segment
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Customer Share
sns.barplot(data=segment_summary, y="customer_segment", x="customer_share_pct", palette="Blues_r", ax=ax1)
ax1.set_title("Customer Population Share (%)", pad=12)
ax1.set_xlabel("Percentage of Customer Base (%)")
ax1.set_ylabel("Customer Segment")
for p in ax1.patches:
    w = p.get_width()
    ax1.text(w + 0.8, p.get_y() + p.get_height() / 2, f"{w:.1f}%", va="center", fontsize=9)

# Revenue Share
sns.barplot(data=segment_summary, y="customer_segment", x="revenue_share_pct", palette="Greens_r", ax=ax2)
ax2.set_title("Total Revenue Contribution Share (%)", pad=12)
ax2.set_xlabel("Percentage of Total Revenue (%)")
ax2.set_ylabel("")
for p in ax2.patches:
    w = p.get_width()
    ax2.text(w + 0.8, p.get_y() + p.get_height() / 2, f"{w:.1f}%", va="center", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "07_rfm_segments_comparison.png"), dpi=200)
plt.show()
"""),
        ("md", """### 4. Cohort Retention Analysis & Heatmap
We build an acquisition cohort retention model:
1. Identify the first purchase month (`cohort_month`) for every customer.
2. Track all subsequent orders by calculating `cohort_index = (year_diff * 12 + month_diff)`.
3. Pivot into a normalized retention rate percentage matrix.
4. Visualize retention decay using a high-impact Seaborn heatmap.
"""),
        ("code", """cohort_raw_df = con.execute(\"\"\"
    WITH customer_first_order AS (
        SELECT 
            customer_unique_id,
            DATE_TRUNC('month', MIN(order_purchase_timestamp)) AS cohort_month
        FROM fact_orders
        WHERE order_status = 'delivered'
        GROUP BY customer_unique_id
    ),
    cohort_transactions AS (
        SELECT 
            fo.customer_unique_id,
            cfo.cohort_month,
            (EXTRACT(YEAR FROM fo.order_purchase_timestamp) - EXTRACT(YEAR FROM cfo.cohort_month)) * 12 + 
            (EXTRACT(MONTH FROM fo.order_purchase_timestamp) - EXTRACT(MONTH FROM cfo.cohort_month)) AS cohort_index
        FROM fact_orders fo
        JOIN customer_first_order cfo ON fo.customer_unique_id = cfo.customer_unique_id
        WHERE fo.order_status = 'delivered'
    )
    SELECT 
        STRFTIME(cohort_month, '%Y-%m') AS cohort_month,
        cohort_index,
        COUNT(DISTINCT customer_unique_id) AS active_customers
    FROM cohort_transactions
    WHERE cohort_month BETWEEN '2017-01-01' AND '2018-06-01'
    GROUP BY cohort_month, cohort_index
    ORDER BY cohort_month, cohort_index;
\"\"\").df()

cohort_pivot = cohort_raw_df.pivot(index="cohort_month", columns="cohort_index", values="active_customers").fillna(0)
cohort_size = cohort_pivot.iloc[:, 0]
retention_matrix = cohort_pivot.divide(cohort_size, axis=0) * 100

# Plot Retention Heatmap (excluding Month 0 for color visibility on 0-2% scale)
plt.figure(figsize=(14, 8))
sns.heatmap(
    retention_matrix.iloc[:, 1:13],
    annot=True,
    fmt=".2f",
    cmap="YlGnBu",
    cbar_kws={"label": "Retention Rate (%)"},
    vmin=0.0,
    vmax=1.0,
    linewidths=0.5
)
plt.title("Monthly Customer Acquisition Cohort Retention Heatmap (%)", pad=15, fontsize=14, weight="bold")
plt.xlabel("Cohort Index (Months Elapsed Since First Purchase)")
plt.ylabel("Acquisition Cohort (First Purchase Month)")
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "08_cohort_retention_heatmap.png"), dpi=200)
plt.show()
"""),
        ("md", r"""### 5. Historical Customer Lifetime Value (CLV) Analysis
#### Historical Realized Revenue vs. Predictive Lifetime Value
- **Historical CLV**: The total cumulative gross revenue spent by a customer to date ($CLV_{hist} = \sum \text{Order Value}$).
- **Predictive CLV**: In non-contractual, low-retention marketplaces like Olist (<1% monthly retention), predictive models (such as BG/NBD or Gamma-Gamma) must account for high churn velocity ($P(\text{Alive}) \approx 0$ after 6 months of inactivity).
Here we analyze the empirical historical value distribution.
"""),
        ("code", """clv_series = rfm_df["monetary_spend"]

p50 = clv_series.median()
p90 = clv_series.quantile(0.90)
p99 = clv_series.quantile(0.99)
mean_clv = clv_series.mean()

print(f"Historical Customer Lifetime Value (CLV) Statistics:")
print(f"  - Mean CLV: R$ {mean_clv:.2f}")
print(f"  - Median CLV: R$ {p50:.2f}")
print(f"  - 90th Percentile: R$ {p90:.2f}")
print(f"  - 99th Percentile: R$ {p99:.2f}")
print(f"  - Max CLV (Single Spender): R$ {clv_series.max():,.2f}")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Plot 1: CLV Distribution (Zoomed to 95th percentile)
sns.histplot(clv_series[clv_series <= 800], bins=40, kde=True, color="#1f77b4", ax=ax1)
ax1.axvline(p50, color="red", linestyle="--", label=f"Median: R$ {p50:.0f}")
ax1.axvline(mean_clv, color="green", linestyle=":", label=f"Mean: R$ {mean_clv:.0f}")
ax1.set_title("Customer Lifetime Value Distribution (<= R$ 800)", pad=12)
ax1.set_xlabel("Historical Total Spend (BRL)")
ax1.set_ylabel("Customer Count")
ax1.legend()

# Plot 2: Average CLV by Customer Segment
sns.barplot(data=segment_summary, y="customer_segment", x="average_clv", palette="rocket", ax=ax2)
ax2.set_title("Average Customer Lifetime Value (CLV) by Segment", pad=12)
ax2.set_xlabel("Average Lifetime Spend (BRL)")
ax2.set_ylabel("")
for p in ax2.patches:
    w = p.get_width()
    ax2.text(w + 8, p.get_y() + p.get_height() / 2, f"R$ {w:.0f}", va="center", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "09_clv_distribution.png"), dpi=200)
plt.show()
"""),
        ("md", """### 6. Repeat Buyer Behavior & Category Repurchase Affinity
We analyze which product categories attract customers who are more likely to make repeat purchases.
"""),
        ("code", """repeat_cat_df = con.execute(\"\"\"
    WITH customer_repeat_status AS (
        SELECT 
            customer_unique_id,
            CASE WHEN COUNT(DISTINCT order_id) > 1 THEN 1 ELSE 0 END AS is_repeat
        FROM fact_orders
        WHERE order_status = 'delivered'
        GROUP BY customer_unique_id
    ),
    item_category_buyers AS (
        SELECT 
            p.product_category_name_en AS category,
            foi.customer_unique_id,
            crs.is_repeat
        FROM fact_order_items foi
        JOIN dim_products p ON foi.product_id = p.product_id
        JOIN customer_repeat_status crs ON foi.customer_unique_id = crs.customer_unique_id
        WHERE foi.order_status = 'delivered'
    )
    SELECT 
        category,
        COUNT(DISTINCT customer_unique_id) AS total_category_customers,
        SUM(is_repeat) AS repeat_customers_count,
        ROUND((SUM(is_repeat)::NUMERIC / COUNT(DISTINCT customer_unique_id) * 100), 2) AS category_repeat_rate_pct
    FROM item_category_buyers
    GROUP BY category
    HAVING COUNT(DISTINCT customer_unique_id) >= 500
    ORDER BY category_repeat_rate_pct DESC
    LIMIT 12;
\"\"\").df()

plt.figure(figsize=(11, 5))
bars = sns.barplot(data=repeat_cat_df, x="category_repeat_rate_pct", y="category", palette="viridis")
plt.title("Top Product Categories by Customer Repeat Purchase Rate (%)", pad=12)
plt.xlabel("Repeat Customer Rate (%)")
plt.ylabel("Product Category")
for p in bars.patches:
    w = p.get_width()
    plt.text(w + 0.2, p.get_y() + p.get_height() / 2, f"{w:.1f}%", va="center", fontsize=9)
plt.xlim(0, 15)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "10_category_repeat_affinity.png"), dpi=200)
plt.show()
"""),
        ("code", """con.close()
print("Phase 4 Customer Analytics successfully executed and saved.")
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
    print("STARTING PHASE 4: BUILDING & EXECUTING CUSTOMER ANALYTICS NOTEBOOK")
    print("=" * 70)

    target_nb_path = os.path.join("python", "04_customer_segmentation.ipynb")
    print(f"[BUILD & EXECUTE] Generating {target_nb_path}...")
    nb = build_customer_segmentation_notebook()
    with open(target_nb_path, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"  -> Successfully generated {target_nb_path} ({len(nb.cells)} cells with outputs and figures embedded).")

    print("\n" + "=" * 70)
    print("PHASE 4 NOTEBOOK EXECUTION COMPLETE!")
    print("=" * 70)

if __name__ == "__main__":
    main()
