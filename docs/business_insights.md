# Verified Business Insights

**Scope:** Supplied Olist extract, purchase dates 2016-09-04 to 2018-10-17. Delivered-order metrics use delivered orders. Currency is BRL. These are descriptive findings, not causal conclusions.

## 1. Delivery completion dominates the order mix
- **Finding:** 96,478 of 99,441 orders were delivered, a delivered share of **97.02%**.
- **Business implication:** Most recorded orders reached delivered status, so delivered-order metrics represent the large majority of the order base.
- **Possible recommendation:** Track delivered share alongside each non-delivered status over time, rather than using a single combined failure bucket.

## 2. Cancellations are relatively low, but unavailable orders are a separate material status
- **Finding:** 625 orders were canceled, a cancellation rate of **0.63%** (625 / 99,441). A further 609 orders were marked unavailable.
- **Business implication:** Cancellation and unavailability are distinct outcomes and should not be merged into one metric without an explicit definition.
- **Possible recommendation:** Monitor cancellation and unavailable counts separately by purchase period and customer state. Add reason codes in a future source dataset if operational root-cause analysis is required; reasons are not present here.

## 3. Delivered Gross Order Value is R$15.42 million
- **Finding:** Delivered Gross Order Value was **R$15,419,773.75** and average order value was **R$159.83**.
- **Business implication:** This is the delivered order-value baseline for the extract. GOV includes freight and must not be described as net revenue or profit.
- **Possible recommendation:** Use GOV and AOV together for period monitoring, and show recorded payment value as a separate measure.

## 4. Freight represents 14.26% of delivered Gross Order Value
- **Finding:** Delivered freight value was **R$2,198,275.64**, against merchandise value of **R$13,221,498.11**. Freight was **14.26%** of delivered GOV.
- **Business implication:** Freight is a meaningful component of customer order value and should remain visible rather than being silently combined with merchandise.
- **Possible recommendation:** Compare freight share across categories, regions, and periods before considering shipping-policy changes. The dataset does not establish shipping cost or margin.

## 5. November 2017 was the strongest month by delivered Gross Order Value
- **Finding:** **November 2017** recorded the highest monthly delivered GOV at **R$1,153,364.20**.
- **Business implication:** The observed monthly sales peak may be relevant to historical demand and operational planning, but the data alone do not establish why the peak occurred.
- **Possible recommendation:** Compare inventory availability, fulfillment capacity, and promotional calendars against this period if those additional datasets become available.

## 6. Late delivery affected 6.77% of eligible delivered orders
- **Finding:** 6,534 of 96,470 delivered orders with an actual delivery timestamp were late, a late-delivery rate of **6.77%**. Eight delivered orders lacked an actual delivery timestamp.
- **Business implication:** Timeliness is measurable for almost all delivered orders, but the eight missing timestamps should remain visible as a data-quality exception.
- **Possible recommendation:** Track late rate and missing timestamp count together. Investigate late orders by purchase period and geography; do not attribute an order-level delay to an individual seller without shipment-level evidence.

## 7. Review scores are high on average and coverage is strong
- **Finding:** Average delivered-order review score was **4.16 / 5**, with review coverage of **99.33%** (95,832 scored delivered orders out of 96,478).
- **Business implication:** The extract contains broad review coverage, while the average alone can conceal low-score pockets.
- **Possible recommendation:** Segment review distributions by category, region, and delivery outcome before prioritizing service improvements. Keep fractional scores and missing reviews intact.

## 8. Period-specific repeat purchase rate is 3.00%
- **Finding:** 2,801 of 93,358 active delivered-order customers had at least two delivered orders in the full selected extract period: **3.00%**.
- **Business implication:** Repeat purchasing is a relatively small share of active customer identities under this period-specific definition. This is not a lifetime repeat flag or a retention rate for a mature cohort.
- **Possible recommendation:** Explore customer retention initiatives and compare repeat purchase rates across acquisition periods and customer states. A proper retention cohort analysis would require additional cohort-window reporting.

## 9. Sales are geographically concentrated in the Southeast
- **Finding:** São Paulo contributed **R$5,771,942.70**, or **37.43%** of delivered GOV. São Paulo, Rio de Janeiro, and Minas Gerais together contributed **62.55%**.
- **Business implication:** A large portion of observed delivered order value is concentrated in three states.
- **Possible recommendation:** Use regional demand concentration when planning service coverage and inventory placement, while checking delivery performance and customer experience by state.

## 10. Health & beauty leads category value; the top seller has R$247,007.06 in attributed item value
- **Finding:** The top three categories by delivered item value were **health_beauty (R$1,412,089.53)**, **watches_gifts (R$1,264,333.12)**, and **bed_bath_table (R$1,225,209.26)**. The highest seller-attributed item value was **R$247,007.06**.
- **Business implication:** Category value is distributed across several substantial categories, while seller-level attributed value provides a view of marketplace contribution.
- **Possible recommendation:** Review category assortment, stock availability, and seller service performance together. Attributed item value includes item freight and is not seller payout, profit, or proof of seller-caused delivery performance.

## Calculation and interpretation guardrails
- Order-level GOV, AOV, payment, delivery, and review metrics come from fact_orders.
- Category, product, and seller attributed value comes from fact_order_items.item_total_value for lines whose parent order is delivered.
- Do not aggregate order totals after joining to raw item lines.
- Cancellation rate uses all orders in the same purchase cohort.
- Late/on-time rates exclude delivered orders with missing actual delivery timestamps.
- Recommendations above are possible next steps, not measured outcomes or causal claims.
