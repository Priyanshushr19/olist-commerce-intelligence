# Power BI DAX Measures Reference Catalog

This document provides the definitive analytical specification for all 46 production DAX measures deployed in the `Ecommerce_Intelligence.pbip` semantic model.

Measures are centralized inside the dedicated `_Measures` table and categorized across 5 business performance domains.

---

## 1. Core Platform KPIs (`01_Core_KPIs`)

### `[Total Revenue]`
- **DAX Formula**:
  ```dax
  Total Revenue = SUM(fact_orders[total_order_value])
  ```
- **Format**: Currency (`"R$"\ #,0.00;("R$"\ #,0.00);"R$"\ 0.00`)
- **Business Description**: Calculates total Gross Merchandise Value (GMV), combining net catalog items value and customer-invoiced shipping fees.
- **Analytical Value**: R$ 15,419,773.75 across delivered orders (R$ 15,868,853.44 across all platform order statuses).

### `[Item Sales GMV]`
- **DAX Formula**:
  ```dax
  Item Sales GMV = SUM(fact_orders[total_items_value])
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Business Description**: Net product catalog merchandise value before shipping charges and taxes.
- **Analytical Value**: R$ 13,221,498.11 realized.

### `[Freight Invoiced]`
- **DAX Formula**:
  ```dax
  Freight Invoiced = SUM(fact_orders[total_freight_value])
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Business Description**: Aggregate shipping and postal charges billed to end customers.
- **Analytical Value**: R$ 2,198,275.64 realized.

### `[Freight Burden %]`
- **DAX Formula**:
  ```dax
  Freight Burden % = DIVIDE([Freight Invoiced], [Total Revenue], 0)
  ```
- **Format**: Percentage (`0.0%`)
- **Business Description**: Proportion of total consumer transaction value absorbed by shipping logistics.
- **Analytical Value**: 17.3% across Brazil, rising to 32%+ in remote North/Northeast states.

### `[Total Orders Placed]`
- **DAX Formula**:
  ```dax
  Total Orders Placed = DISTINCTCOUNT(fact_orders[order_id])
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Count of distinct purchase transactions submitted.
- **Analytical Value**: 99,441 orders placed.

### `[Delivered Orders]`
- **DAX Formula**:
  ```dax
  Delivered Orders = CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = "delivered")
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Count of orders successfully brought to full logistics completion.
- **Analytical Value**: 96,478 orders (97.02% of all placed orders).

### `[Order Fulfillment Rate %]`
- **DAX Formula**:
  ```dax
  Order Fulfillment Rate % = DIVIDE([Delivered Orders], [Total Orders Placed], 0)
  ```
- **Format**: Percentage (`0.0%`)
- **Business Description**: Macro logistics success rate of checkout conversions reaching doorsteps.

### `[Total Customers]`
- **DAX Formula**:
  ```dax
  Total Customers = DISTINCTCOUNT(fact_orders[customer_unique_id])
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Count of distinct natural persons transacting in the active context.
- **Analytical Value**: 96,096 unique customers (93,358 delivered).

### `[Average Order Value (AOV)]`
- **DAX Formula**:
  ```dax
  Average Order Value (AOV) = DIVIDE([Total Revenue], [Total Orders Placed], 0)
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Business Description**: Average gross spending ticket per order placed.
- **Analytical Value**: R$ 159.83 across delivered orders.

### `[Average Basket Size]`
- **DAX Formula**:
  ```dax
  Average Basket Size = DIVIDE(SUM(fact_orders[items_count]), [Total Orders Placed], 0)
  ```
- **Format**: Decimal (`0.00`)
- **Business Description**: Physical item density per shopping cart.
- **Analytical Value**: 1.14 items per order (indicating low cross-category bundling).

### `[Total Items Sold]`
- **DAX Formula**:
  ```dax
  Total Items Sold = SUM(fact_orders[items_count])
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Total physical units fulfilled.
- **Analytical Value**: 112,650 items.

---

## 2. Sales & Time Intelligence (`02_Sales_and_Time_Intelligence`)

### `[Revenue Previous Month]`
- **DAX Formula**:
  ```dax
  Revenue Previous Month = CALCULATE([Total Revenue], DATEADD(dim_dates[date_id], -1, MONTH))
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Business Description**: Prior calendar month gross merchandise value for comparative analysis.

### `[Revenue MoM Growth %]`
- **DAX Formula**:
  ```dax
  Revenue MoM Growth % = 
  VAR CurrentRev = [Total Revenue]
  VAR PrevRev = [Revenue Previous Month]
  RETURN
  IF(
      ISBLANK(PrevRev) || PrevRev = 0,
      BLANK(),
      DIVIDE(CurrentRev - PrevRev, PrevRev, 0)
  )
  ```
- **Format**: Dynamic sign percentage (`+0.0%;-0.0%;0.0%`)
- **Business Description**: Monthly expansion rate of platform sales.
- **Analytical Peak**: November 2017 Black Friday (+70.5% MoM surge to R$ 1.19M).

### `[Orders Previous Month]`
- **DAX Formula**:
  ```dax
  Orders Previous Month = CALCULATE([Total Orders Placed], DATEADD(dim_dates[date_id], -1, MONTH))
  ```
- **Format**: Whole Number (`#,0`)

### `[Orders MoM Growth %]`
- **DAX Formula**:
  ```dax
  Orders MoM Growth % = 
  VAR CurrentOrders = [Total Orders Placed]
  VAR PrevOrders = [Orders Previous Month]
  RETURN
  IF(
      ISBLANK(PrevOrders) || PrevOrders = 0,
      BLANK(),
      DIVIDE(CurrentOrders - PrevOrders, PrevOrders, 0)
  )
  ```
- **Format**: Percentage (`+0.0%;-0.0%;0.0%`)

### `[Cumulative Revenue Running Total]`
- **DAX Formula**:
  ```dax
  Cumulative Revenue Running Total = 
  CALCULATE(
      [Total Revenue],
      FILTER(
          ALL(dim_dates[date_id]),
          dim_dates[date_id] <= MAX(dim_dates[date_id])
      )
  )
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Business Description**: Inception-to-date cumulative revenue trajectory curve.

### `[Credit Card Revenue Share %]`
- **DAX Formula**:
  ```dax
  Credit Card Revenue Share % = 
  DIVIDE(
      CALCULATE([Total Revenue], fact_orders[primary_payment_type] = "credit_card"),
      [Total Revenue],
      0
  )
  ```
- **Format**: Percentage (`0.0%`)
- **Business Description**: Proportion of transactions financed via credit cards (73.9%).

### `[Boleto Revenue Share %]`
- **DAX Formula**:
  ```dax
  Boleto Revenue Share % = 
  DIVIDE(
      CALCULATE([Total Revenue], fact_orders[primary_payment_type] = "boleto"),
      [Total Revenue],
      0
  )
  ```
- **Format**: Percentage (`0.0%`)
- **Business Description**: Proportion settled via cash voucher (19.0%).

---

## 3. Customer Intelligence & RFM (`03_Customer_Intelligence_RFM`)

### `[Repeat Customers Count]`
- **DAX Formula**:
  ```dax
  Repeat Customers Count = 
  CALCULATE(
      DISTINCTCOUNT(dim_customers[customer_unique_id]),
      dim_customers[is_repeat_customer] = 1
  )
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Natural persons with 2 or more lifetime transactions.
- **Analytical Value**: 2,997 customers.

### `[Single Purchase Customers Count]`
- **DAX Formula**:
  ```dax
  Single Purchase Customers Count = 
  CALCULATE(
      DISTINCTCOUNT(dim_customers[customer_unique_id]),
      dim_customers[is_repeat_customer] = 0
  )
  ```
- **Format**: Whole Number (`#,0`)
- **Analytical Value**: 93,099 customers.

### `[Repeat Customer Rate %]`
- **DAX Formula**:
  ```dax
  Repeat Customer Rate % = DIVIDE([Repeat Customers Count], DISTINCTCOUNT(dim_customers[customer_unique_id]), 0)
  ```
- **Format**: Percentage (`0.00%`)
- **Business Description**: Baseline organic customer retention rate.
- **Analytical Value**: 3.12%.

### `[Repeat Customer Revenue]`
- **DAX Formula**:
  ```dax
  Repeat Customer Revenue = 
  CALCULATE(
      [Total Revenue],
      dim_customers[is_repeat_customer] = 1
  )
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 950K+ gross spend.

### `[Repeat Revenue Contribution %]`
- **DAX Formula**:
  ```dax
  Repeat Revenue Contribution % = DIVIDE([Repeat Customer Revenue], [Total Revenue], 0)
  ```
- **Format**: Percentage (`0.0%`)
- **Analytical Value**: 6.16% of total platform GMV.

### `[Customer Lifetime Value (Historical)]`
- **DAX Formula**:
  ```dax
  Customer Lifetime Value (Historical) = DIVIDE([Total Revenue], [Total Customers], 0)
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 166.59 average spend across all customers.

### `[Repeat Customer AOV]`
- **DAX Formula**:
  ```dax
  Repeat Customer AOV = 
  DIVIDE(
      CALCULATE([Total Revenue], dim_customers[is_repeat_customer] = 1),
      CALCULATE([Total Orders Placed], dim_customers[is_repeat_customer] = 1),
      0
  )
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 148.88 per transaction (lifetime spend R$ 316.92).

### `[Single Buyer AOV]`
- **DAX Formula**:
  ```dax
  Single Buyer AOV = 
  DIVIDE(
      CALCULATE([Total Revenue], dim_customers[is_repeat_customer] = 0),
      CALCULATE([Total Orders Placed], dim_customers[is_repeat_customer] = 0),
      0
  )
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 160.85 per transaction.

### `[Customer Tenure Days Avg]`
- **DAX Formula**:
  ```dax
  Customer Tenure Days Avg = AVERAGE(dim_customers[customer_tenure_days])
  ```
- **Format**: Decimal (`0.0`)
- **Business Description**: Elapsed days between first and latest purchase.

### `[RFM Recency Days]`
- **DAX Formula**:
  ```dax
  RFM Recency Days = 
  VAR MaxModelDate = CALCULATE(MAX(fact_orders[order_purchase_timestamp]), ALL(fact_orders))
  VAR CustLastOrder = MAX(fact_orders[order_purchase_timestamp])
  RETURN DATEDIFF(CustLastOrder, MaxModelDate, DAY)
  ```
- **Format**: Whole Number (`#,0`)
- **Business Description**: Inactivity lag in days from the dataset observation horizon.

---

## 4. Product & Category Analytics (`04_Product_and_Category`)

### `[Active Product Catalog SKUs]`
- **DAX Formula**:
  ```dax
  Active Product Catalog SKUs = DISTINCTCOUNT(fact_order_items[product_id])
  ```
- **Format**: Whole Number (`#,0`)
- **Analytical Value**: 32,951 unique product items.

### `[Active Categories Count]`
- **DAX Formula**:
  ```dax
  Active Categories Count = DISTINCTCOUNT(dim_products[product_category_name_en])
  ```
- **Format**: Whole Number (`#,0`)
- **Analytical Value**: 74 distinct product categories.

### `[Category Product GMV]`
- **DAX Formula**:
  ```dax
  Category Product GMV = SUM(fact_order_items[item_price])
  ```
- **Format**: Currency (`"R$"\ #,0.00`)

### `[Category GMV Share %]`
- **DAX Formula**:
  ```dax
  Category GMV Share % = 
  DIVIDE(
      [Category Product GMV],
      CALCULATE([Category Product GMV], ALL(dim_products)),
      0
  )
  ```
- **Format**: Percentage (`0.0%`)

### `[Avg Item Unit Price]`
- **DAX Formula**:
  ```dax
  Avg Item Unit Price = AVERAGE(fact_order_items[item_price])
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 120.65 average unit price.

### `[Avg Item Freight Value]`
- **DAX Formula**:
  ```dax
  Avg Item Freight Value = AVERAGE(fact_order_items[item_freight])
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 19.99 average unit freight.

---

## 5. Logistics & Seller Performance (`05_Logistics_and_Sellers`)

### `[Avg Delivery Duration (Days)]`
- **DAX Formula**:
  ```dax
  Avg Delivery Duration (Days) = AVERAGE(fact_orders[delivery_duration_days])
  ```
- **Format**: Decimal (`0.0`)
- **Business Description**: Actual doorstep delivery turnaround time.
- **Analytical Value**: 12.52 days on average across Brazil.

### `[Avg Estimated Duration (Days)]`
- **DAX Formula**:
  ```dax
  Avg Estimated Duration (Days) = AVERAGE(fact_orders[estimated_duration_days])
  ```
- **Format**: Decimal (`0.0`)
- **Business Description**: Target SLA communicated to buyer during checkout.
- **Analytical Value**: 23.74 days.

### `[Avg Dispatch Lead Time (Days)]`
- **DAX Formula**:
  ```dax
  Avg Dispatch Lead Time (Days) = AVERAGE(fact_orders[dispatch_lead_time_days])
  ```
- **Format**: Decimal (`0.0`)
- **Business Description**: Merchant processing speed to hand package to carrier.
- **Analytical Value**: 3.18 days.

### `[Late Delivery Orders Count]`
- **DAX Formula**:
  ```dax
  Late Delivery Orders Count = 
  CALCULATE(
      DISTINCTCOUNT(fact_orders[order_id]),
      fact_orders[is_delayed] = 1
  )
  ```
- **Format**: Whole Number (`#,0`)
- **Analytical Value**: 7,661 delivered orders.

### `[Late Delivery Rate %]`
- **DAX Formula**:
  ```dax
  Late Delivery Rate % = DIVIDE([Late Delivery Orders Count], [Delivered Orders], 0)
  ```
- **Format**: Percentage (`0.0%`)
- **Analytical Value**: 8.11% delay failure rate.

### `[On-Time Delivery Rate %]`
- **DAX Formula**:
  ```dax
  On-Time Delivery Rate % = 1 - [Late Delivery Rate %]
  ```
- **Format**: Percentage (`0.0%`)
- **Analytical Value**: 91.89% SLA compliance.

### `[Avg Customer Review Rating]`
- **DAX Formula**:
  ```dax
  Avg Customer Review Rating = AVERAGE(fact_orders[review_score])
  ```
- **Format**: Decimal (`0.00`)
- **Analytical Value**: 4.15 stars out of 5.00.

### `[On-Time Delivery Review Score]`
- **DAX Formula**:
  ```dax
  On-Time Delivery Review Score = 
  CALCULATE(
      AVERAGE(fact_orders[review_score]),
      fact_orders[is_delayed] = 0
  )
  ```
- **Format**: Decimal (`0.00`)
- **Analytical Value**: 4.29 stars.

### `[Delayed Orders Review Score]`
- **DAX Formula**:
  ```dax
  Delayed Orders Review Score = 
  CALCULATE(
      AVERAGE(fact_orders[review_score]),
      fact_orders[is_delayed] = 1
  )
  ```
- **Format**: Decimal (`0.00`)
- **Analytical Value**: 2.57 stars.

### `[Review Score Collapse Gap]`
- **DAX Formula**:
  ```dax
  Review Score Collapse Gap = [On-Time Delivery Review Score] - [Delayed Orders Review Score]
  ```
- **Format**: Decimal (`0.00`)
- **Business Description**: Quantifies customer goodwill erosion caused by logistics delays.
- **Analytical Value**: -1.72 stars penalty (46.1% of late orders receive 1-star ratings vs 6.6% on-time; Mann-Whitney U test p < 1e-300).

### `[Active Sellers Count]`
- **DAX Formula**:
  ```dax
  Active Sellers Count = DISTINCTCOUNT(fact_order_items[seller_id])
  ```
- **Format**: Whole Number (`#,0`)
- **Analytical Value**: 3,095 sellers.

### `[Avg Revenue Per Seller]`
- **DAX Formula**:
  ```dax
  Avg Revenue Per Seller = DIVIDE([Total Revenue], [Active Sellers Count], 0)
  ```
- **Format**: Currency (`"R$"\ #,0.00`)
- **Analytical Value**: R$ 4,982.16 gross sales per merchant.
