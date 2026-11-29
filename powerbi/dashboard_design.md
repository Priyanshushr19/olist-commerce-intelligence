# Power BI Enterprise Dashboard Design Specification

## 1. Design System & Visual Architecture

### Canvas Standard
- **Resolution**: 1280 x 720 (16:9 Standard HD).
- **Grid Layout**: 12-column responsive modular grid with 15px standard gutters and 20px outer margin.
- **Background**: Soft Gray Slate (`#F1F5F9`) providing optimal contrast for elevated card containers (`#FFFFFF` with `#E2E8F0` border and 8px border radius).

### Executive Color Palette
- **Primary Accent (Navy/Sapphire)**: `#1E3A8A` (Corporate stability, high-value metrics, executive headers).
- **Secondary Accent (Teal/Emerald)**: `#0D9488` (On-time fulfillment, positive growth, high ratings).
- **Warm Accent (Amber/Gold)**: `#F59E0B` (Installment financing, warnings, moderate tenure).
- **Alert / Risk (Coral Crimson)**: `#EF4444` (Late deliveries, 1-star reviews, customer churn risk).
- **Neutral Dark (Slate Charcoal)**: `#0F172A` / `#1E293B` (Typography, axis lines, titles).
- **Neutral Light (Ghost White)**: `#F8FAFC` (Card backgrounds, hover states).

### Typography Hierarchy
- **Header Title**: Segoe UI Semibold, 16pt, `#1E293B`
- **Visual Title**: Segoe UI Semibold, 11-12pt, `#1E293B`
- **KPI Big Number (Callout Value)**: Segoe UI Bold, 20-24pt, `#1E3A8A`
- **KPI Sub-label / Legend**: Segoe UI Regular, 9pt, `#64748B`
- **Axis & Data Labels**: Segoe UI Regular, 8-9pt, `#334155`

---

## 2. Five-Page Information Architecture

```mermaid
flowchart TD
    subgraph Navigation ["Executive Dashboard Navigation Flow"]
        P1["1. Executive Overview<br/>(Macro GMV, Orders, CSAT, Map)"]
        P2["2. Sales & Revenue Analysis<br/>(Net vs Freight, Financing, MoM)"]
        P3["3. Customer Intelligence<br/>(RFM Personas, Cohorts, CLV)"]
        P4["4. Product & Category Performance<br/>(Pareto 80/20, Price Friction)"]
        P5["5. Logistics & Seller Performance<br/>(Delays, Rating Collapse, SLA)"]
    end
    
    P1 -->|Drill into Revenue| P2
    P1 -->|Drill into Customers| P3
    P1 -->|Drill into Categories| P4
    P1 -->|Drill into Delivery SLAs| P5
```

---

## 3. Detailed Page Layout Specifications

### Page 1: Executive Overview (`ReportSection_ExecutiveOverview`)
- **Business Goal**: Give C-Suite leadership and Directors an instantaneous 360-degree pulse of platform growth, fulfillment health, and market penetration.
- **Visual Inventory**:
  1. **Top KPI Strip (6 Cards)**:
     - Card 1: `[Total Revenue]` (R$ 15.42M)
     - Card 2: `[Delivered Orders]` (96,478)
     - Card 3: `[Total Customers]` (93,358)
     - Card 4: `[Average Order Value]` (R$ 159.83)
     - Card 5: `[On-Time Delivery Rate %]` (91.89%)
     - Card 6: `[Avg Customer Review Rating]` (4.15 ★)
  2. **Combo Chart (Left Main)**: Monthly GMV & Orders Trajectory (Columns = `[Total Revenue]`, Line = `[Total Orders Placed]`). Highlights November 2017 Black Friday inflection point.
  3. **Clustered Bar Chart (Right Top)**: Top 10 Product Categories by Revenue (Bed Bath Table, Health Beauty, Computers Accessories, Sports Leisure, Watches Gifts).
  4. **Clustered Column Chart (Bottom Left)**: Regional Revenue by Brazilian State (SP accounts for 42.1% of national volume, followed by RJ, MG, RS, PR).
  5. **Donut Chart (Bottom Center)**: Order Fulfillment Status (Delivered 97.0%, Shipped 1.1%, Canceled 0.6%).
  6. **Interactive Slicer Panel (Bottom Right)**: Date hierarchy slider (`dim_dates[year]`, `quarter`), state dropdown, and order status selector.

### Page 2: Sales & Revenue Analysis (`ReportSection_SalesRevenue`)
- **Business Goal**: Evaluate pricing health, unit economics, shipping charge dynamics, and Brazilian consumer financing mechanics.
- **Visual Inventory**:
  1. **Top KPI Strip (5 Cards)**:
     - Card 1: `[Total Revenue]` (R$ 15.42M)
     - Card 2: `[Item Sales GMV]` (R$ 13.22M)
     - Card 3: `[Freight Invoiced]` (R$ 2.20M)
     - Card 4: `[Freight Burden %]` (17.3% national average)
     - Card 5: `[Credit Card Revenue Share %]` (73.9%)
  2. **Stacked Area Chart (Left Main)**: Net Item Revenue vs Freight Shipping Trajectory over time, illustrating seasonal freight scaling.
  3. **MoM Growth Bar Chart (Right Top)**: Month-over-Month Revenue Growth % with dynamic positive/negative divergence.
  4. **Donut Chart (Bottom Left)**: Payment Instrument Revenue Share (Credit Card 73.9%, Boleto Bancário 19.0%, Voucher 5.6%, Debit Card 1.5%).
  5. **Dual-Axis Combo Chart (Bottom Center)**: Installment Financing Adoption vs Average Order Value. Demonstrates that orders with 8-10 installments boast 2.4x higher AOV (R$ 320+) than 1-installment orders (R$ 135).
  6. **Line Chart (Bottom Right)**: Inception-to-Date Cumulative GMV Progression curve.

### Page 3: Customer Intelligence (`ReportSection_CustomerIntelligence`)
- **Business Goal**: Uncover the dynamics of customer retention, RFM behavioral personas, acquisition cohort decay, and customer lifetime value.
- **Visual Inventory**:
  1. **Top KPI Strip (5 Cards)**:
     - Card 1: `[Total Customers]` (96,096 unique natural buyers)
     - Card 2: `[Repeat Customers Count]` (2,997 returning buyers)
     - Card 3: `[Repeat Customer Rate %]` (3.12% retention baseline)
     - Card 4: `[Repeat Revenue Contribution %]` (6.16% of GMV)
     - Card 5: `[Repeat Customer AOV]` (R$ 316.92 lifetime spend vs R$ 160.85 single buyer spend)
  2. **Combo Chart (Left Main)**: RFM Customer Persona Distribution (Columns = Customer Headcount, Line = Gross Spend Contribution). Compares Champions, Loyal Customers, Promising, and Hibernating segments.
  3. **Treemap (Right Top)**: Customer Lifetime Value (CLV) Tier Distribution (R$ 0-100, R$ 100-250, R$ 250-500, R$ 500-1,000, R$ 1,000+).
  4. **Matrix Visual (Bottom Left)**: Monthly Cohort Retention Matrix (Acquisition Cohorts 2017-01 through 2018-08 across Index Months 0 to 18, demonstrating the critical ~0.5% monthly retention plateau).
  5. **Clustered Column Chart (Bottom Right)**: Repeat Purchase Time Interval Distribution, visually highlighting the distinct 29.0-day median re-order cycle.

### Page 4: Product & Category Performance (`ReportSection_ProductCategory`)
- **Business Goal**: Optimize inventory catalog mix, identify revenue drivers via the Pareto Principle, and uncover shipping freight barriers.
- **Visual Inventory**:
  1. **Top KPI Strip (5 Cards)**:
     - Card 1: `[Active Product Catalog SKUs]` (32,951 SKUs)
     - Card 2: `[Active Categories Count]` (74 product categories)
     - Card 3: Pareto Milestone (17 Categories = 80.0% GMV)
     - Card 4: `[Avg Item Unit Price]` (R$ 120.65)
     - Card 5: `[Avg Item Freight Value]` (R$ 19.99)
  2. **Pareto 80/20 Curve (Left Main)**: Category Revenue Bars ranked descending with cumulative percentage line intersecting the 80% reference threshold at category #17.
  3. **Clustered Horizontal Bar Chart (Right Top)**: Top 15 Best-Selling Categories by Volume & Sales.
  4. **Scatter Plot (Bottom Left)**: Logistics Friction Matrix (Item Unit Price on X-axis vs Freight Value on Y-axis, sized by Physical Packaging Volume). Highlights bulky low-cost items with freight exceeding 35% of product price.
  5. **Scatter Plot (Bottom Right)**: Category Satisfaction Matrix (Average Review Score on Y-axis vs Category GMV on X-axis), separating high-growth high-satisfaction categories from troubled lines.

### Page 5: Logistics & Seller Performance (`ReportSection_LogisticsSeller`)
- **Business Goal**: Diagnose the critical operational breakdown between delivery delays and customer satisfaction collapse.
- **Visual Inventory**:
  1. **Top KPI Strip (5 Cards)**:
     - Card 1: `[Avg Delivery Duration (Days)]` (12.52 Days actual)
     - Card 2: `[Avg Estimated Duration (Days)]` (23.74 Days promised SLA)
     - Card 3: `[Late Delivery Rate %]` (8.11% failure rate)
     - Card 4: `[Late Delivery Orders Count]` (7,661 late orders)
     - Card 5: `[Review Score Collapse Gap]` (-1.72 Stars drop)
  2. **Satisfaction Collapse Chart (Left Main)**: Clustered Column Chart demonstrating the precipitous drop from 4.29 stars (On-Time) to 2.57 stars (Delayed), with 1-star reviews surging from 6.6% to 46.1%.
  3. **Clustered Bar Chart (Right Top)**: Actual Doorstep Delivery Days vs Promised Customer SLA across Brazilian Destination States.
  4. **Horizontal Bar Chart (Bottom Left)**: State Logistics Bottlenecks ranked by Delay Rate % (Amapá 34.6%, Maranhão 21.3%, Alagoas 20.8%, Ceará 16.2% vs São Paulo 5.4%).
  5. **Scatter Plot (Bottom Right)**: Seller Fulfillment Speed: Merchant Dispatch Lead Time (Days) vs Sold Item Volume, pinpointing slow fulfillment merchants causing downstream carrier missed SLAs.

---

## 4. Cross-Filtering, Drill-Through & Slicer Strategy

- **Bidirectional Star-Schema Filtering**: Selecting a product category on Page 1 or Page 4 filters all order and customer metrics via `fact_order_items` -> `fact_orders`.
- **Temporal Slicers**: Sync slicers enabled across all 5 pages for Year and Quarter.
- **Geographic Cross-Highlighting**: Clicking any Brazilian State (e.g., SP or RJ) cross-highlights all KPIs, carrier transit durations, and payment method preferences for that specific regional market.
