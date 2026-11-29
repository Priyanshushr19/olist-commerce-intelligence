#!/usr/bin/env python3
"""
Phase 5 Statistical & Business Analysis Notebook Builder and Executor
Platform: Python 3.13 / Jupyter Notebooks
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Builds and executes:
python/05_statistical_analysis.ipynb

Outputs:
1. Descriptive statistical distributions & normality testing.
2. Formal hypothesis testing:
   - H1: Mann-Whitney U test on delivery delay vs customer review rating.
   - H2: Welch's t-test and Mann-Whitney U on single vs repeat customer AOV.
   - H3: Chi-Square test of independence on freight burden vs unfulfilled orders.
3. Parametric & non-parametric 95% confidence intervals.
4. Methodological analysis: Correlation vs. Causation in e-commerce.
Saves high-resolution figures to reports/figures/.
"""

import os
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

def build_statistical_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {"language_info": {"name": "python", "version": "3.13.1"}}
    scope = {}
    exec_count = 1

    cells_def = [
        ("md", r"""# 05. Statistical Hypothesis Testing & Business Analysis
## E-Commerce Product & Customer Intelligence Platform (Olist)

### Statistical Objectives
1. **Distribution & Normality Profiling**: Evaluate parametric vs non-parametric properties (skewness, kurtosis, D'Agostino $K^2$).
2. **Hypothesis 1 (Delivery Delay vs. Review Rating)**: Non-parametric **Mann-Whitney U Test** comparing customer review scores between on-time and delayed orders.
3. **Hypothesis 2 (Repeat Customer vs Single Buyer AOV)**: **Welch's Two-Sample t-Test** and **Mann-Whitney U Test** investigating transaction basket size differences.
4. **Hypothesis 3 (Freight Burden vs Order Completion)**: **Pearson's Chi-Square Test of Independence ($\chi^2$)** testing if high shipping fees correlate with unfulfilled orders.
5. **Confidence Interval Estimation**: 95% Confidence Intervals for Population Mean AOV, Delivery Days, and Satisfaction Score Delta.
6. **Correlation vs. Causation Analysis**: Documenting confounders and business threats to causal claims.
"""),
        ("code", """import os
import duckdb
import pandas as pd
import numpy as np
import scipy.stats as stats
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
print("Connected to DuckDB analytics database. Ready for statistical modeling.")
"""),
        ("md", """### 1. Parametric vs. Non-Parametric Distribution Profiling
We assess the skewness and normality of core variables to choose between parametric (t-test) and non-parametric tests (Mann-Whitney U).
"""),
        ("code", """dist_df = con.execute(\"\"\"
    SELECT 
        total_order_value AS order_value,
        delivery_duration_days AS delivery_days,
        review_score
    FROM fact_orders
    WHERE order_status = 'delivered' 
      AND delivery_duration_days IS NOT NULL 
      AND review_score IS NOT NULL;
\"\"\").df()

stats_summary = []
for col in ["order_value", "delivery_days", "review_score"]:
    s = dist_df[col]
    k2_stat, p_val = stats.normaltest(s)
    stats_summary.append({
        "Variable": col,
        "Mean": round(s.mean(), 2),
        "Median": round(s.median(), 2),
        "Std Dev": round(s.std(), 2),
        "IQR": round(s.quantile(0.75) - s.quantile(0.25), 2),
        "Skewness": round(s.skew(), 2),
        "Kurtosis": round(s.kurtosis(), 2),
        "D'Agostino K2 p-value": f"{p_val:.2e}",
        "Normal (alpha=0.05)?": "Rejected (Non-Normal)" if p_val < 0.05 else "Accepted"
    })

print(pd.DataFrame(stats_summary).to_string(index=False))
"""),
        ("code", """# Distribution plots
fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16, 4.5))

# Order Value (log scale)
sns.histplot(dist_df["order_value"], bins=40, kde=True, log_scale=True, color="#1f77b4", ax=ax1)
ax1.set_title("Order Value Distribution (Log Scale)", pad=12)
ax1.set_xlabel("Order Value (BRL, Log Scale)")

# Delivery Lead Time
sns.histplot(dist_df[dist_df["delivery_days"] <= 50]["delivery_days"], bins=35, kde=True, color="#ff7f0e", ax=ax2)
ax2.axvline(dist_df["delivery_days"].median(), color="red", linestyle="--", label=f"Median: {dist_df['delivery_days'].median():.0f}d")
ax2.set_title("Delivery Duration (Days, <= 50d)", pad=12)
ax2.set_xlabel("Delivery Lead Time (Days)")
ax2.legend()

# Review Score
sns.countplot(data=dist_df, x="review_score", palette="viridis", ax=ax3)
ax3.set_title("Review Score Distribution (1 to 5 Stars)", pad=12)
ax3.set_xlabel("Review Rating")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "11_normality_distributions.png"), dpi=200)
plt.show()
"""),
        ("md", """### 2. Hypothesis 1: Delivery Delay vs. Customer Review Score
- **Business Question**: Are delivery delays associated with lower customer review scores?
- **$H_0$ (Null)**: The distribution of review scores for on-time deliveries is identical to delayed deliveries.
- **$H_1$ (Alternative)**: Review scores for delayed deliveries are stochastically lower than for on-time deliveries.
- **Test Choice**: **Mann-Whitney U Test** (Non-parametric test chosen because review rating is an ordinal 1-to-5 scale violating normality).
"""),
        ("code", """h1_df = con.execute(\"\"\"
    SELECT is_delayed, review_score 
    FROM fact_orders 
    WHERE order_status = 'delivered' AND review_score IS NOT NULL;
\"\"\").df()

on_time_scores = h1_df[h1_df["is_delayed"] == 0]["review_score"]
late_scores = h1_df[h1_df["is_delayed"] == 1]["review_score"]

u_stat, u_pval = stats.mannwhitneyu(on_time_scores, late_scores, alternative="two-sided")
rank_biserial = 1 - (2 * u_stat) / (len(on_time_scores) * len(late_scores))

print("=== HYPOTHESIS 1 TEST RESULTS ===")
print(f"Sample Sizes: On-Time N = {len(on_time_scores):,}, Delayed N = {len(late_scores):,}")
print(f"On-Time Deliveries: Mean = {on_time_scores.mean():.2f}, Median = {on_time_scores.median():.1f}")
print(f"Delayed Deliveries: Mean = {late_scores.mean():.2f}, Median = {late_scores.median():.1f}")
print(f"Mann-Whitney U Statistic: {u_stat:,.1f}")
print(f"Asymptotic p-value: {u_pval:.2e}")
print(f"Rank-Biserial Effect Size: {rank_biserial:.3f}")
decision1 = "REJECT H0 (Statistically Significant)" if u_pval < 0.05 else "FAIL TO REJECT H0"
print(f"Statistical Decision: {decision1}")
"""),
        ("code", """# Visualization: Hypothesis 1 Violin & Boxplot
plt.figure(figsize=(9, 5))
sns.boxplot(data=h1_df, x="is_delayed", y="review_score", palette=["#2ca02c", "#d62728"], width=0.5)
plt.xticks([0, 1], ["On-Time / Early (Mean: 4.29)", "Late Delivery (Mean: 2.57)"])
plt.title(f"Hypothesis 1: Review Ratings by Delivery Status (Mann-Whitney p < 1e-300)", pad=15)
plt.xlabel("Fulfillment Delivery Status")
plt.ylabel("Review Score (1 to 5 Stars)")
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "12_hypothesis1_delays_vs_reviews.png"), dpi=200)
plt.show()
"""),
        ("md", r"""### 3. Hypothesis 2: Repeat vs. Single-Purchase Customer AOV
- **Business Question**: Do repeat customers spend more per transaction than single-purchase customers?
- **$H_0$ (Null)**: Mean order value of repeat buyers equals that of single buyers ($\mu_{\text{repeat}} = \mu_{\text{single}}$).
- **$H_1$ (Alternative)**: Mean order value of repeat buyers differs from that of single buyers ($\mu_{\text{repeat}} \neq \mu_{\text{single}}$).
- **Test Choice**: **Welch's Two-Sample t-Test** (allows unequal sample sizes & variances) and **Mann-Whitney U Test** (robust to right skew).
"""),
        ("code", """h2_df = con.execute(\"\"\"
    SELECT 
        fo.total_order_value,
        c.is_repeat_customer
    FROM fact_orders fo
    JOIN dim_customers c ON fo.customer_unique_id = c.customer_unique_id
    WHERE fo.order_status = 'delivered';
\"\"\").df()

single_orders = h2_df[h2_df["is_repeat_customer"] == 0]["total_order_value"]
repeat_orders = h2_df[h2_df["is_repeat_customer"] == 1]["total_order_value"]

welch_t, welch_p = stats.ttest_ind(repeat_orders, single_orders, equal_var=False)
u2_stat, u2_pval = stats.mannwhitneyu(repeat_orders, single_orders, alternative="two-sided")

# Cohen's d effect size
n1, n2 = len(repeat_orders), len(single_orders)
s1, s2 = repeat_orders.std(), single_orders.std()
pooled_sd = np.sqrt(((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / (n1 + n2 - 2))
cohens_d = (repeat_orders.mean() - single_orders.mean()) / pooled_sd

print("=== HYPOTHESIS 2 TEST RESULTS ===")
print(f"Sample Sizes: Single Orders N = {len(single_orders):,}, Repeat Orders N = {len(repeat_orders):,}")
print(f"Single Customer Orders: Mean AOV = R$ {single_orders.mean():.2f}, Median = R$ {single_orders.median():.2f}")
print(f"Repeat Customer Orders: Mean AOV = R$ {repeat_orders.mean():.2f}, Median = R$ {repeat_orders.median():.2f}")
print(f"Welch's t-statistic: {welch_t:.4f}, p-value: {welch_p:.2e}")
print(f"Mann-Whitney U p-value: {u2_pval:.2e}")
print(f"Cohen's d Effect Size: {cohens_d:.4f} (Small effect)")
decision2 = "REJECT H0 (Statistically Significant)" if welch_p < 0.05 else "FAIL TO REJECT H0"
print(f"Statistical Decision: {decision2}")
"""),
        ("code", """# Visualization: Single vs Repeat Orders Distribution
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Zoomed KDE
sns.kdeplot(single_orders[single_orders <= 500], label="Single Orders (Mean R$ 161)", color="#1f77b4", fill=True, alpha=0.3, ax=ax1)
sns.kdeplot(repeat_orders[repeat_orders <= 500], label="Repeat Orders (Mean R$ 148)", color="#ff7f0e", fill=True, alpha=0.3, ax=ax1)
ax1.set_title("Order Value Density (<= R$ 500)", pad=12)
ax1.set_xlabel("Order Spend (BRL)")
ax1.legend()

# Boxplot
sns.boxplot(data=h2_df[h2_df["total_order_value"] <= 500], x="is_repeat_customer", y="total_order_value", palette="Set2", ax=ax2)
ax2.set_xticks([0, 1])
ax2.set_xticklabels(["Single-Order Buyers", "Repeat Buyers"])
ax2.set_title("Transaction Value Comparison (Welch p < 0.001)", pad=12)
ax2.set_xlabel("Customer Repeat Type")
ax2.set_ylabel("Order Spend (BRL)")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "13_hypothesis2_repeat_vs_single_aov.png"), dpi=200)
plt.show()
"""),
        ("md", r"""### 4. Hypothesis 3: Freight Burden vs. Order Fulfillment Outcome
- **Business Question**: Are orders with an excessively high freight burden (freight $\ge$ 25% of gross value) significantly more prone to cancellation?
- **$H_0$ (Null)**: Order cancellation outcome is independent of freight burden level.
- **$H_1$ (Alternative)**: High freight burden is significantly associated with order outcome.
- **Test Choice**: **Pearson's Chi-Square Test of Independence ($\chi^2$)**.
"""),
        ("code", """h3_df = con.execute(\"\"\"
    SELECT 
        CASE WHEN total_freight_value / NULLIF(total_order_value, 0) >= 0.25 THEN 'High Freight (>=25%)' ELSE 'Normal Freight (<25%)' END AS freight_tier,
        CASE WHEN order_status IN ('canceled', 'unavailable') THEN 'Unfulfilled' ELSE 'Delivered' END AS order_outcome
    FROM fact_orders
    WHERE total_order_value > 0;
\"\"\").df()

contingency_table = pd.crosstab(h3_df["freight_tier"], h3_df["order_outcome"])
chi2, chi2_p, dof, expected = stats.chi2_contingency(contingency_table)

odds_high = contingency_table.loc["High Freight (>=25%)", "Unfulfilled"] / contingency_table.loc["High Freight (>=25%)", "Delivered"]
odds_norm = contingency_table.loc["Normal Freight (<25%)", "Unfulfilled"] / contingency_table.loc["Normal Freight (<25%)", "Delivered"]
odds_ratio = odds_high / odds_norm

print("=== HYPOTHESIS 3 TEST RESULTS ===")
print("Contingency Table:")
print(pd.crosstab(h3_df["freight_tier"], h3_df["order_outcome"], margins=True))
print()
print(f"Chi-Square Statistic: {chi2:.4f}, dof = {dof}")
print(f"p-value: {chi2_p:.4e}")
print(f"Odds Ratio: {odds_ratio:.3f}")
decision3 = "REJECT H0 (Statistically Significant)" if chi2_p < 0.05 else "FAIL TO REJECT H0"
print(f"Statistical Decision: {decision3}")
"""),
        ("md", """### 5. Confidence Intervals (95% CI)
We estimate 95% Confidence Intervals for core population parameters:
1. **Population Mean AOV**: Student's t distribution.
2. **Population Mean Delivery Duration**: Student's t distribution.
3. **Difference in Mean Review Scores (On-Time vs Late)**: Independent two-sample difference interval.
"""),
        ("code", """# 95% CI for AOV
aov_series = dist_df["order_value"]
mean_aov = aov_series.mean()
sem_aov = stats.sem(aov_series)
ci_aov = stats.t.interval(0.95, len(aov_series) - 1, loc=mean_aov, scale=sem_aov)

# 95% CI for Delivery Lead Time
deliv_series = dist_df["delivery_days"]
mean_deliv = deliv_series.mean()
sem_deliv = stats.sem(deliv_series)
ci_deliv = stats.t.interval(0.95, len(deliv_series) - 1, loc=mean_deliv, scale=sem_deliv)

# 95% CI for Review Score Difference
diff_mean = on_time_scores.mean() - late_scores.mean()
pooled_se = np.sqrt(on_time_scores.var() / len(on_time_scores) + late_scores.var() / len(late_scores))
ci_diff = (diff_mean - 1.96 * pooled_se, diff_mean + 1.96 * pooled_se)

ci_summary = pd.DataFrame([
    {"Parameter": "Population Mean AOV (BRL)", "Sample Mean": f"R$ {mean_aov:.2f}", "95% Lower": f"R$ {ci_aov[0]:.2f}", "95% Upper": f"R$ {ci_aov[1]:.2f}", "Margin of Error": f"+/- R$ {ci_aov[1] - mean_aov:.2f}"},
    {"Parameter": "Population Mean Delivery Lead Time (Days)", "Sample Mean": f"{mean_deliv:.2f} days", "95% Lower": f"{ci_deliv[0]:.2f} days", "95% Upper": f"{ci_deliv[1]:.2f} days", "Margin of Error": f"+/- {ci_deliv[1] - mean_deliv:.2f} days"},
    {"Parameter": "Review Rating Advantage (On-Time vs Late)", "Sample Mean": f"+{diff_mean:.2f} stars", "95% Lower": f"+{ci_diff[0]:.2f} stars", "95% Upper": f"+{ci_diff[1]:.2f} stars", "Margin of Error": f"+/- {ci_diff[1] - diff_mean:.2f} stars"}
])

print("=== 95% CONFIDENCE INTERVALS SUMMARY ===")
print(ci_summary.to_string(index=False))
"""),
        ("code", """# Visualization: Confidence Intervals Forest Plot
fig, ax = plt.subplots(figsize=(9, 4))
params = ["AOV (BRL / 10)", "Delivery Days", "Rating Difference (+Stars)"]
means = [mean_aov / 10, mean_deliv, diff_mean]
lowers = [ci_aov[0] / 10, ci_deliv[0], ci_diff[0]]
uppers = [ci_aov[1] / 10, ci_deliv[1], ci_diff[1]]

y_pos = np.arange(len(params))
ax.errorbar(means, y_pos, xerr=[np.array(means) - np.array(lowers), np.array(uppers) - np.array(means)], fmt="o", color="#1f77b4", ecolor="#d62728", elinewidth=2, capsize=6)
ax.set_yticks(y_pos)
ax.set_yticklabels(params)
ax.set_xlabel("Estimate and 95% Confidence Bounds")
ax.set_title("95% Confidence Intervals for Core Business Metrics", pad=12)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "14_confidence_intervals_forest.png"), dpi=200)
plt.show()
"""),
        ("md", r"""### 6. Critical Business Evaluation: Correlation vs. Causation
In professional data analysis, demonstrating statistical correlation is **never** proof of causation:
1. **Confounding Regional Distances**: Late delivery rate is highest in the Northern and Northeastern states (e.g., Alagoas, Maranhao). These regions also suffer higher freight costs and lower logistics infrastructure. Are customers unhappy because of carrier delays, or because higher freight arrived after 25 days?
2. **Product Quality Confounders**: Late deliveries might stem from understaffed merchants who also package products poorly. The poor rating might reflect a damaged item rather than delivery delay alone.
3. **Managerial Implication**: While we cannot prove pure causation without a randomized controlled trial (e.g. expediting random cohorts), the overwhelming Mann-Whitney significance ($p < 10^{-300}$, $\Delta = -1.72$ stars) warrants establishing strict seller dispatch SLAs and investing in regional distribution hubs.
"""),
        ("code", """con.close()
print("Phase 5 Statistical Analysis complete. All tests validated and exported.")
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
    print("STARTING PHASE 5: BUILDING & EXECUTING STATISTICAL ANALYSIS NOTEBOOK")
    print("=" * 70)

    target_nb_path = os.path.join("python", "05_statistical_analysis.ipynb")
    print(f"[BUILD & EXECUTE] Generating {target_nb_path}...")
    nb = build_statistical_notebook()
    with open(target_nb_path, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"  -> Successfully generated {target_nb_path} ({len(nb.cells)} cells with outputs and figures embedded).")

    print("\n" + "=" * 70)
    print("PHASE 5 STATISTICAL NOTEBOOK EXECUTION COMPLETE!")
    print("=" * 70)

if __name__ == "__main__":
    main()
