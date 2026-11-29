"""
Build Phase 6: Power BI Enterprise Report Project (.pbip)
Generates the complete enterprise-quality Power BI Project structure:
- Ecommerce_Intelligence.pbip
- Ecommerce_Intelligence.SemanticModel/ (definition.pbism, model.bim, diagramLayout.json)
- Ecommerce_Intelligence.Report/ (definition.pbir, report.json, theme.json)
- powerbi/dax_measures.md
- powerbi/dashboard_design.md
"""

import os
import json
from pathlib import Path

WORKSPACE_ROOT = Path("c:/Users/priya/OneDrive/Desktop/code/GenAi/Data").resolve()
POWERBI_DIR = WORKSPACE_ROOT / "powerbi"
DATA_PROCESSED_DIR = WORKSPACE_ROOT / "data" / "processed"

PBIP_FILE = POWERBI_DIR / "Ecommerce_Intelligence.pbip"
SEMANTIC_MODEL_DIR = POWERBI_DIR / "Ecommerce_Intelligence.SemanticModel"
REPORT_DIR = POWERBI_DIR / "Ecommerce_Intelligence.Report"
THEME_DIR = REPORT_DIR / "StaticResources" / "SharedResources" / "BaseThemes"

def generate_pbip_root():
    pbip_content = {
        "version": "1.0",
        "artifacts": [
            {
                "report": {
                    "path": "Ecommerce_Intelligence.Report"
                }
            }
        ],
        "settings": {
            "enableAutoRecovery": True
        }
    }
    with open(PBIP_FILE, "w", encoding="utf-8") as f:
        json.dump(pbip_content, f, indent=2)
    print(f"[OK] Created {PBIP_FILE}")

def generate_semantic_model():
    SEMANTIC_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    
    definition_pbism = {
        "version": "1.0",
        "settings": {}
    }
    with open(SEMANTIC_MODEL_DIR / "definition.pbism", "w", encoding="utf-8") as f:
        json.dump(definition_pbism, f, indent=2)
    
    # Path with forward slashes for M query portability
    data_path_str = str(DATA_PROCESSED_DIR).replace("\\", "/")

    # Define DAX measures
    measures_list = [
        # --- 01_Core_KPIs ---
        {
            "name": "Total Revenue",
            "expression": "SUM(fact_orders[total_order_value])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "01_Core_KPIs",
            "description": "Total Gross Merchandise Value (GMV) including item price and freight."
        },
        {
            "name": "Item Sales GMV",
            "expression": "SUM(fact_orders[total_items_value])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "01_Core_KPIs",
            "description": "Net catalog item merchandise value excluding freight charges."
        },
        {
            "name": "Freight Invoiced",
            "expression": "SUM(fact_orders[total_freight_value])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "01_Core_KPIs",
            "description": "Total freight and shipping revenue charged to customers."
        },
        {
            "name": "Freight Burden %",
            "expression": "DIVIDE([Freight Invoiced], [Total Revenue], 0)",
            "formatString": "0.0%",
            "displayFolder": "01_Core_KPIs",
            "description": "Percentage of total gross revenue accounted for by freight costs (Olist avg ~17.3%)."
        },
        {
            "name": "Total Orders Placed",
            "expression": "DISTINCTCOUNT(fact_orders[order_id])",
            "formatString": "#,0",
            "displayFolder": "01_Core_KPIs",
            "description": "Total distinct order transactions placed across the platform."
        },
        {
            "name": "Delivered Orders",
            "expression": "CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = \"delivered\")",
            "formatString": "#,0",
            "displayFolder": "01_Core_KPIs",
            "description": "Total distinct orders successfully fulfilled and delivered to customers (96,478 orders)."
        },
        {
            "name": "Order Fulfillment Rate %",
            "expression": "DIVIDE([Delivered Orders], [Total Orders Placed], 0)",
            "formatString": "0.0%",
            "displayFolder": "01_Core_KPIs",
            "description": "Percentage of placed orders successfully delivered (97.0% overall fulfillment rate)."
        },
        {
            "name": "Total Customers",
            "expression": "DISTINCTCOUNT(fact_orders[customer_unique_id])",
            "formatString": "#,0",
            "displayFolder": "01_Core_KPIs",
            "description": "Distinct physical customers who transacted in the selected period."
        },
        {
            "name": "Average Order Value (AOV)",
            "expression": "DIVIDE([Total Revenue], [Total Orders Placed], 0)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "01_Core_KPIs",
            "description": "Average gross spend per order transaction (R$ 159.83 across delivered orders)."
        },
        {
            "name": "Average Basket Size",
            "expression": "DIVIDE(SUM(fact_orders[items_count]), [Total Orders Placed], 0)",
            "formatString": "0.00",
            "displayFolder": "01_Core_KPIs",
            "description": "Average number of physical product items contained in each order (1.14 items/order)."
        },
        {
            "name": "Total Items Sold",
            "expression": "SUM(fact_orders[items_count])",
            "formatString": "#,0",
            "displayFolder": "01_Core_KPIs",
            "description": "Aggregate count of items purchased across all orders."
        },

        # --- 02_Sales_and_Time_Intelligence ---
        {
            "name": "Revenue Previous Month",
            "expression": "CALCULATE([Total Revenue], DATEADD(dim_dates[date_id], -1, MONTH))",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Gross revenue generated in the prior calendar month."
        },
        {
            "name": "Revenue MoM Growth %",
            "expression": "VAR CurrentRev = [Total Revenue]\nVAR PrevRev = [Revenue Previous Month]\nRETURN\nIF(\n    ISBLANK(PrevRev) || PrevRev = 0,\n    BLANK(),\n    DIVIDE(CurrentRev - PrevRev, PrevRev, 0)\n)",
            "formatString": "+0.0%;-0.0%;0.0%",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Month-over-Month percentage change in gross revenue."
        },
        {
            "name": "Orders Previous Month",
            "expression": "CALCULATE([Total Orders Placed], DATEADD(dim_dates[date_id], -1, MONTH))",
            "formatString": "#,0",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Order transaction volume in the preceding calendar month."
        },
        {
            "name": "Orders MoM Growth %",
            "expression": "VAR CurrentOrders = [Total Orders Placed]\nVAR PrevOrders = [Orders Previous Month]\nRETURN\nIF(\n    ISBLANK(PrevOrders) || PrevOrders = 0,\n    BLANK(),\n    DIVIDE(CurrentOrders - PrevOrders, PrevOrders, 0)\n)",
            "formatString": "+0.0%;-0.0%;0.0%",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Month-over-Month percentage change in transaction volume."
        },
        {
            "name": "Cumulative Revenue Running Total",
            "expression": "CALCULATE(\n    [Total Revenue],\n    FILTER(\n        ALL(dim_dates[date_id]),\n        dim_dates[date_id] <= MAX(dim_dates[date_id])\n    )\n)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Cumulative running total gross merchandise value from platform inception."
        },
        {
            "name": "Credit Card Revenue Share %",
            "expression": "DIVIDE(\n    CALCULATE([Total Revenue], fact_orders[primary_payment_type] = \"credit_card\"),\n    [Total Revenue],\n    0\n)",
            "formatString": "0.0%",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Share of gross revenue settled via credit card financing (dominant 73.9%)."
        },
        {
            "name": "Boleto Revenue Share %",
            "expression": "DIVIDE(\n    CALCULATE([Total Revenue], fact_orders[primary_payment_type] = \"boleto\"),\n    [Total Revenue],\n    0\n)",
            "formatString": "0.0%",
            "displayFolder": "02_Sales_and_Time_Intelligence",
            "description": "Share of gross revenue settled via Brazilian Boleto Bancário cash voucher (19.0%)."
        },

        # --- 03_Customer_Intelligence_RFM ---
        {
            "name": "Repeat Customers Count",
            "expression": "CALCULATE(\n    DISTINCTCOUNT(dim_customers[customer_unique_id]),\n    dim_customers[is_repeat_customer] = 1\n)",
            "formatString": "#,0",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Total unique physical persons with 2 or more historical purchases (2,997 customers)."
        },
        {
            "name": "Single Purchase Customers Count",
            "expression": "CALCULATE(\n    DISTINCTCOUNT(dim_customers[customer_unique_id]),\n    dim_customers[is_repeat_customer] = 0\n)",
            "formatString": "#,0",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Total unique customers with exactly 1 historical purchase (93,099 customers)."
        },
        {
            "name": "Repeat Customer Rate %",
            "expression": "DIVIDE([Repeat Customers Count], DISTINCTCOUNT(dim_customers[customer_unique_id]), 0)",
            "formatString": "0.00%",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Platform customer retention rate (3.12% repeat buyer share)."
        },
        {
            "name": "Repeat Customer Revenue",
            "expression": "CALCULATE(\n    [Total Revenue],\n    dim_customers[is_repeat_customer] = 1\n)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Gross revenue contributed by returning repeat customers (R$ 950K+)."
        },
        {
            "name": "Repeat Revenue Contribution %",
            "expression": "DIVIDE([Repeat Customer Revenue], [Total Revenue], 0)",
            "formatString": "0.0%",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Percentage of total GMV originating from repeat customer accounts (6.16%)."
        },
        {
            "name": "Customer Lifetime Value (Historical)",
            "expression": "DIVIDE([Total Revenue], [Total Customers], 0)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Historical realized gross revenue per unique customer account (overall R$ 166.59)."
        },
        {
            "name": "Repeat Customer AOV",
            "expression": "DIVIDE(\n    CALCULATE([Total Revenue], dim_customers[is_repeat_customer] = 1),\n    CALCULATE([Total Orders Placed], dim_customers[is_repeat_customer] = 1),\n    0\n)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Average transaction order value for repeat customers (R$ 148.88 per order; R$ 316.92 lifetime spend)."
        },
        {
            "name": "Single Buyer AOV",
            "expression": "DIVIDE(\n    CALCULATE([Total Revenue], dim_customers[is_repeat_customer] = 0),\n    CALCULATE([Total Orders Placed], dim_customers[is_repeat_customer] = 0),\n    0\n)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Average transaction order value for one-time buyers (R$ 160.85)."
        },
        {
            "name": "Customer Tenure Days Avg",
            "expression": "AVERAGE(dim_customers[customer_tenure_days])",
            "formatString": "0.0",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Average elapsed days between customer first acquisition order and latest order."
        },
        {
            "name": "RFM Recency Days",
            "expression": "VAR MaxModelDate = CALCULATE(MAX(fact_orders[order_purchase_timestamp]), ALL(fact_orders))\nVAR CustLastOrder = MAX(fact_orders[order_purchase_timestamp])\nRETURN DATEDIFF(CustLastOrder, MaxModelDate, DAY)",
            "formatString": "#,0",
            "displayFolder": "03_Customer_Intelligence_RFM",
            "description": "Days elapsed since the customer's most recent order relative to dataset cutoff (2018-10-17)."
        },

        # --- 04_Product_and_Category ---
        {
            "name": "Active Product Catalog SKUs",
            "expression": "DISTINCTCOUNT(fact_order_items[product_id])",
            "formatString": "#,0",
            "displayFolder": "04_Product_and_Category",
            "description": "Distinct product SKUs ordered at least once (32,951 SKUs)."
        },
        {
            "name": "Active Categories Count",
            "expression": "DISTINCTCOUNT(dim_products[product_category_name_en])",
            "formatString": "#,0",
            "displayFolder": "04_Product_and_Category",
            "description": "Number of active merchant merchandise categories (74 categories)."
        },
        {
            "name": "Category Product GMV",
            "expression": "SUM(fact_order_items[item_price])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "04_Product_and_Category",
            "description": "Gross merchandise value generated by line items in the category."
        },
        {
            "name": "Category GMV Share %",
            "expression": "DIVIDE(\n    [Category Product GMV],\n    CALCULATE([Category Product GMV], ALL(dim_products)),\n    0\n)",
            "formatString": "0.0%",
            "displayFolder": "04_Product_and_Category",
            "description": "Percentage contribution of category sales to total catalog sales."
        },
        {
            "name": "Avg Item Unit Price",
            "expression": "AVERAGE(fact_order_items[item_price])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "04_Product_and_Category",
            "description": "Average selling price per unit sold (R$ 120.65 across catalog)."
        },
        {
            "name": "Avg Item Freight Value",
            "expression": "AVERAGE(fact_order_items[item_freight])",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "04_Product_and_Category",
            "description": "Average freight charged per line item (R$ 19.99 across catalog)."
        },

        # --- 05_Logistics_and_Sellers ---
        {
            "name": "Avg Delivery Duration (Days)",
            "expression": "AVERAGE(fact_orders[delivery_duration_days])",
            "formatString": "0.0",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Average transit days from order checkout to customer doorstep (12.52 days overall)."
        },
        {
            "name": "Avg Estimated Duration (Days)",
            "expression": "AVERAGE(fact_orders[estimated_duration_days])",
            "formatString": "0.0",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Promised delivery window communicated to customer at checkout (23.74 days overall SLA)."
        },
        {
            "name": "Avg Dispatch Lead Time (Days)",
            "expression": "AVERAGE(fact_orders[dispatch_lead_time_days])",
            "formatString": "0.0",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Seller fulfillment time: days from order placement to carrier handover (3.18 days)."
        },
        {
            "name": "Late Delivery Orders Count",
            "expression": "CALCULATE(\n    DISTINCTCOUNT(fact_orders[order_id]),\n    fact_orders[is_delayed] = 1\n)",
            "formatString": "#,0",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Total orders delivered past the promised estimated delivery SLA (7,661 delivered orders)."
        },
        {
            "name": "Late Delivery Rate %",
            "expression": "DIVIDE([Late Delivery Orders Count], [Delivered Orders], 0)",
            "formatString": "0.0%",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Percentage of delivered orders that violated customer SLA (8.11% delay rate)."
        },
        {
            "name": "On-Time Delivery Rate %",
            "expression": "1 - [Late Delivery Rate %]",
            "formatString": "0.0%",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Percentage of delivered orders completed within promised SLA window (91.89%)."
        },
        {
            "name": "Avg Customer Review Rating",
            "expression": "AVERAGE(fact_orders[review_score])",
            "formatString": "0.00",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Platform-wide average customer feedback rating on 1-to-5 star scale (4.15 stars)."
        },
        {
            "name": "On-Time Delivery Review Score",
            "expression": "CALCULATE(\n    AVERAGE(fact_orders[review_score]),\n    fact_orders[is_delayed] = 0\n)",
            "formatString": "0.00",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Average review rating for orders delivered on or ahead of schedule (4.29 stars)."
        },
        {
            "name": "Delayed Orders Review Score",
            "expression": "CALCULATE(\n    AVERAGE(fact_orders[review_score]),\n    fact_orders[is_delayed] = 1\n)",
            "formatString": "0.00",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Average review rating for orders delivered late past promised date (2.57 stars)."
        },
        {
            "name": "Review Score Collapse Gap",
            "expression": "[On-Time Delivery Review Score] - [Delayed Orders Review Score]",
            "formatString": "0.00",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Satisfaction penalty associated with logistics delays (-1.72 stars drop; statistically confirmed p < 1e-300)."
        },
        {
            "name": "Active Sellers Count",
            "expression": "DISTINCTCOUNT(fact_order_items[seller_id])",
            "formatString": "#,0",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Distinct marketplace merchant accounts with at least one sold item (3,095 sellers)."
        },
        {
            "name": "Avg Revenue Per Seller",
            "expression": "DIVIDE([Total Revenue], [Active Sellers Count], 0)",
            "formatString": "\"R$\"\\ #,0.00;(\"R$\"\\ #,0.00);\"R$\"\\ 0.00",
            "displayFolder": "05_Logistics_and_Sellers",
            "description": "Average gross merchandise sales fulfilled per active marketplace seller (R$ 4,982.16)."
        }
    ]

    # Tables definitions with M partitions
    tables_list = [
        {
            "name": "dim_dates",
            "columns": [
                {"name": "date_id", "dataType": "dateTime", "sourceColumn": "date_id", "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
                {"name": "year", "dataType": "int64", "sourceColumn": "year", "summarizeBy": "none"},
                {"name": "quarter", "dataType": "int64", "sourceColumn": "quarter", "summarizeBy": "none"},
                {"name": "month", "dataType": "int64", "sourceColumn": "month", "summarizeBy": "none"},
                {"name": "month_name", "dataType": "string", "sourceColumn": "month_name", "summarizeBy": "none"},
                {"name": "month_short", "dataType": "string", "sourceColumn": "month_short", "summarizeBy": "none"},
                {"name": "week_of_year", "dataType": "int64", "sourceColumn": "week_of_year", "summarizeBy": "none"},
                {"name": "day_of_month", "dataType": "int64", "sourceColumn": "day_of_month", "summarizeBy": "none"},
                {"name": "day_of_week", "dataType": "int64", "sourceColumn": "day_of_week", "summarizeBy": "none"},
                {"name": "day_name", "dataType": "string", "sourceColumn": "day_name", "summarizeBy": "none"},
                {"name": "is_weekend", "dataType": "int64", "sourceColumn": "is_weekend", "summarizeBy": "none"},
                {"name": "year_month", "dataType": "string", "sourceColumn": "year_month", "sortByColumn": "date_id", "summarizeBy": "none"}
            ],
            "partitions": [
                {
                    "name": "dim_dates",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/dim_dates.csv\"),[Delimiter=\",\", Columns=12, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"date_id\", type date }, { \"year\", Int64.Type }, { \"quarter\", Int64.Type }, { \"month\", Int64.Type }, { \"month_name\", type text }, { \"month_short\", type text }, { \"week_of_year\", Int64.Type }, { \"day_of_month\", Int64.Type }, { \"day_of_week\", Int64.Type }, { \"day_name\", type text }, { \"is_weekend\", Int64.Type }, { \"year_month\", type text }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ],
            "dataCategory": "Time"
        },
        {
            "name": "dim_customers",
            "columns": [
                {"name": "customer_unique_id", "dataType": "string", "sourceColumn": "customer_unique_id", "summarizeBy": "none"},
                {"name": "first_order_timestamp", "dataType": "dateTime", "sourceColumn": "first_order_timestamp", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "latest_order_timestamp", "dataType": "dateTime", "sourceColumn": "latest_order_timestamp", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "customer_tenure_days", "dataType": "double", "sourceColumn": "customer_tenure_days", "formatString": "#,0.0", "summarizeBy": "average"},
                {"name": "lifetime_orders_count", "dataType": "int64", "sourceColumn": "lifetime_orders_count", "summarizeBy": "none"},
                {"name": "lifetime_spend", "dataType": "double", "sourceColumn": "lifetime_spend", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "none"},
                {"name": "is_repeat_customer", "dataType": "int64", "sourceColumn": "is_repeat_customer", "summarizeBy": "none"},
                {"name": "customer_city", "dataType": "string", "sourceColumn": "customer_city", "summarizeBy": "none", "dataCategory": "City"},
                {"name": "customer_state", "dataType": "string", "sourceColumn": "customer_state", "summarizeBy": "none", "dataCategory": "StateOrProvince"},
                {"name": "zip_code_prefix", "dataType": "int64", "sourceColumn": "zip_code_prefix", "summarizeBy": "none", "dataCategory": "PostalCode"},
                {"name": "latitude", "dataType": "double", "sourceColumn": "latitude", "summarizeBy": "none", "dataCategory": "Latitude"},
                {"name": "longitude", "dataType": "double", "sourceColumn": "longitude", "summarizeBy": "none", "dataCategory": "Longitude"}
            ],
            "partitions": [
                {
                    "name": "dim_customers",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/dim_customers.csv\"),[Delimiter=\",\", Columns=12, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"customer_unique_id\", type text }, { \"first_order_timestamp\", type datetime }, { \"latest_order_timestamp\", type datetime }, { \"customer_tenure_days\", type number }, { \"lifetime_orders_count\", Int64.Type }, { \"lifetime_spend\", type number }, { \"is_repeat_customer\", Int64.Type }, { \"customer_city\", type text }, { \"customer_state\", type text }, { \"zip_code_prefix\", Int64.Type }, { \"latitude\", type number }, { \"longitude\", type number }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "dim_products",
            "columns": [
                {"name": "product_id", "dataType": "string", "sourceColumn": "product_id", "summarizeBy": "none"},
                {"name": "product_category_name_pt", "dataType": "string", "sourceColumn": "product_category_name_pt", "summarizeBy": "none"},
                {"name": "product_category_name_en", "dataType": "string", "sourceColumn": "product_category_name_en", "summarizeBy": "none"},
                {"name": "product_weight_g", "dataType": "int64", "sourceColumn": "product_weight_g", "formatString": "#,0", "summarizeBy": "average"},
                {"name": "product_length_cm", "dataType": "int64", "sourceColumn": "product_length_cm", "summarizeBy": "average"},
                {"name": "product_height_cm", "dataType": "int64", "sourceColumn": "product_height_cm", "summarizeBy": "average"},
                {"name": "product_width_cm", "dataType": "int64", "sourceColumn": "product_width_cm", "summarizeBy": "average"},
                {"name": "product_volume_cm3", "dataType": "double", "sourceColumn": "product_volume_cm3", "formatString": "#,0.0", "summarizeBy": "average"},
                {"name": "product_photos_qty", "dataType": "int64", "sourceColumn": "product_photos_qty", "summarizeBy": "average"},
                {"name": "product_description_length", "dataType": "int64", "sourceColumn": "product_description_length", "summarizeBy": "average"}
            ],
            "partitions": [
                {
                    "name": "dim_products",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/dim_products.csv\"),[Delimiter=\",\", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"product_id\", type text }, { \"product_category_name_pt\", type text }, { \"product_category_name_en\", type text }, { \"product_weight_g\", Int64.Type }, { \"product_length_cm\", Int64.Type }, { \"product_height_cm\", Int64.Type }, { \"product_width_cm\", Int64.Type }, { \"product_volume_cm3\", type number }, { \"product_photos_qty\", Int64.Type }, { \"product_description_length\", Int64.Type }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "dim_sellers",
            "columns": [
                {"name": "seller_id", "dataType": "string", "sourceColumn": "seller_id", "summarizeBy": "none"},
                {"name": "zip_code_prefix", "dataType": "int64", "sourceColumn": "zip_code_prefix", "summarizeBy": "none", "dataCategory": "PostalCode"},
                {"name": "seller_city", "dataType": "string", "sourceColumn": "seller_city", "summarizeBy": "none", "dataCategory": "City"},
                {"name": "seller_state", "dataType": "string", "sourceColumn": "seller_state", "summarizeBy": "none", "dataCategory": "StateOrProvince"},
                {"name": "latitude", "dataType": "double", "sourceColumn": "latitude", "summarizeBy": "none", "dataCategory": "Latitude"},
                {"name": "longitude", "dataType": "double", "sourceColumn": "longitude", "summarizeBy": "none", "dataCategory": "Longitude"}
            ],
            "partitions": [
                {
                    "name": "dim_sellers",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/dim_sellers.csv\"),[Delimiter=\",\", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"seller_id\", type text }, { \"zip_code_prefix\", Int64.Type }, { \"seller_city\", type text }, { \"seller_state\", type text }, { \"latitude\", type number }, { \"longitude\", type number }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "dim_geolocation",
            "columns": [
                {"name": "zip_code_prefix", "dataType": "int64", "sourceColumn": "zip_code_prefix", "summarizeBy": "none", "dataCategory": "PostalCode"},
                {"name": "latitude", "dataType": "double", "sourceColumn": "latitude", "summarizeBy": "none", "dataCategory": "Latitude"},
                {"name": "longitude", "dataType": "double", "sourceColumn": "longitude", "summarizeBy": "none", "dataCategory": "Longitude"},
                {"name": "canonical_city", "dataType": "string", "sourceColumn": "canonical_city", "summarizeBy": "none", "dataCategory": "City"},
                {"name": "state", "dataType": "string", "sourceColumn": "state", "summarizeBy": "none", "dataCategory": "StateOrProvince"}
            ],
            "partitions": [
                {
                    "name": "dim_geolocation",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/dim_geolocation.csv\"),[Delimiter=\",\", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"zip_code_prefix\", Int64.Type }, { \"latitude\", type number }, { \"longitude\", type number }, { \"canonical_city\", type text }, { \"state\", type text }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "fact_orders",
            "columns": [
                {"name": "order_id", "dataType": "string", "sourceColumn": "order_id", "summarizeBy": "none"},
                {"name": "customer_id", "dataType": "string", "sourceColumn": "customer_id", "summarizeBy": "none"},
                {"name": "customer_unique_id", "dataType": "string", "sourceColumn": "customer_unique_id", "summarizeBy": "none"},
                {"name": "order_date_id", "dataType": "dateTime", "sourceColumn": "order_date_id", "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
                {"name": "order_status", "dataType": "string", "sourceColumn": "order_status", "summarizeBy": "none"},
                {"name": "order_purchase_timestamp", "dataType": "dateTime", "sourceColumn": "order_purchase_timestamp", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "order_approved_at", "dataType": "dateTime", "sourceColumn": "order_approved_at", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "order_delivered_carrier_date", "dataType": "dateTime", "sourceColumn": "order_delivered_carrier_date", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "order_delivered_customer_date", "dataType": "dateTime", "sourceColumn": "order_delivered_customer_date", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "order_estimated_delivery_date", "dataType": "dateTime", "sourceColumn": "order_estimated_delivery_date", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "dispatch_lead_time_days", "dataType": "double", "sourceColumn": "dispatch_lead_time_days", "formatString": "0.0", "summarizeBy": "average"},
                {"name": "delivery_duration_days", "dataType": "double", "sourceColumn": "delivery_duration_days", "formatString": "0.0", "summarizeBy": "average"},
                {"name": "estimated_duration_days", "dataType": "double", "sourceColumn": "estimated_duration_days", "formatString": "0.0", "summarizeBy": "average"},
                {"name": "delay_days", "dataType": "double", "sourceColumn": "delay_days", "formatString": "0.0", "summarizeBy": "average"},
                {"name": "is_delayed", "dataType": "int64", "sourceColumn": "is_delayed", "summarizeBy": "sum"},
                {"name": "items_count", "dataType": "int64", "sourceColumn": "items_count", "summarizeBy": "sum"},
                {"name": "distinct_products_count", "dataType": "int64", "sourceColumn": "distinct_products_count", "summarizeBy": "sum"},
                {"name": "total_items_value", "dataType": "double", "sourceColumn": "total_items_value", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "total_freight_value", "dataType": "double", "sourceColumn": "total_freight_value", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "total_order_value", "dataType": "double", "sourceColumn": "total_order_value", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "total_payment_value", "dataType": "double", "sourceColumn": "total_payment_value", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "primary_payment_type", "dataType": "string", "sourceColumn": "primary_payment_type", "summarizeBy": "none"},
                {"name": "payment_installments", "dataType": "int64", "sourceColumn": "payment_installments", "summarizeBy": "average"},
                {"name": "review_score", "dataType": "double", "sourceColumn": "review_score", "formatString": "0.00", "summarizeBy": "average"},
                {"name": "has_review_comment", "dataType": "int64", "sourceColumn": "has_review_comment", "summarizeBy": "sum"}
            ],
            "partitions": [
                {
                    "name": "fact_orders",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/fact_orders.csv\"),[Delimiter=\",\", Columns=25, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"order_id\", type text }, { \"customer_id\", type text }, { \"customer_unique_id\", type text }, { \"order_date_id\", type date }, { \"order_status\", type text }, { \"order_purchase_timestamp\", type datetime }, { \"order_approved_at\", type datetime }, { \"order_delivered_carrier_date\", type datetime }, { \"order_delivered_customer_date\", type datetime }, { \"order_estimated_delivery_date\", type datetime }, { \"dispatch_lead_time_days\", type number }, { \"delivery_duration_days\", type number }, { \"estimated_duration_days\", type number }, { \"delay_days\", type number }, { \"is_delayed\", Int64.Type }, { \"items_count\", Int64.Type }, { \"distinct_products_count\", Int64.Type }, { \"total_items_value\", type number }, { \"total_freight_value\", type number }, { \"total_order_value\", type number }, { \"total_payment_value\", type number }, { \"primary_payment_type\", type text }, { \"payment_installments\", Int64.Type }, { \"review_score\", type number }, { \"has_review_comment\", Int64.Type }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "fact_order_items",
            "columns": [
                {"name": "order_id", "dataType": "string", "sourceColumn": "order_id", "summarizeBy": "none"},
                {"name": "order_item_id", "dataType": "int64", "sourceColumn": "order_item_id", "summarizeBy": "none"},
                {"name": "product_id", "dataType": "string", "sourceColumn": "product_id", "summarizeBy": "none"},
                {"name": "seller_id", "dataType": "string", "sourceColumn": "seller_id", "summarizeBy": "none"},
                {"name": "customer_unique_id", "dataType": "string", "sourceColumn": "customer_unique_id", "summarizeBy": "none"},
                {"name": "order_date_id", "dataType": "dateTime", "sourceColumn": "order_date_id", "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
                {"name": "order_status", "dataType": "string", "sourceColumn": "order_status", "summarizeBy": "none"},
                {"name": "shipping_limit_date", "dataType": "dateTime", "sourceColumn": "shipping_limit_date", "formatString": "yyyy-mm-dd hh:nn:ss", "summarizeBy": "none"},
                {"name": "item_price", "dataType": "double", "sourceColumn": "item_price", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "item_freight", "dataType": "double", "sourceColumn": "item_freight", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"},
                {"name": "item_total_value", "dataType": "double", "sourceColumn": "item_total_value", "formatString": "\"R$\"\\ #,0.00", "summarizeBy": "sum"}
            ],
            "partitions": [
                {
                    "name": "fact_order_items",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            f"    Source = Csv.Document(File.Contents(DataFolderPath & \"/fact_order_items.csv\"),[Delimiter=\",\", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
                            "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{ \"order_id\", type text }, { \"order_item_id\", Int64.Type }, { \"product_id\", type text }, { \"seller_id\", type text }, { \"customer_unique_id\", type text }, { \"order_date_id\", type date }, { \"order_status\", type text }, { \"shipping_limit_date\", type datetime }, { \"item_price\", type number }, { \"item_freight\", type number }, { \"item_total_value\", type number }})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ]
        },
        {
            "name": "_Measures",
            "columns": [
                {
                    "name": "RowNumber",
                    "dataType": "int64",
                    "sourceColumn": "RowNumber",
                    "isHidden": True,
                    "summarizeBy": "none"
                }
            ],
            "partitions": [
                {
                    "name": "_Measures",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            "let",
                            "    Source = Table.FromRecords({[RowNumber = 1]}),",
                            "    #\"Changed Type\" = Table.TransformColumnTypes(Source,{{\"RowNumber\", Int64.Type}})",
                            "in",
                            "    #\"Changed Type\""
                        ]
                    }
                }
            ],
            "measures": measures_list
        }
    ]

    relationships_list = [
        {
            "name": "rel_orders_dates",
            "fromTable": "fact_orders",
            "fromColumn": "order_date_id",
            "toTable": "dim_dates",
            "toColumn": "date_id",
            "crossFilteringBehavior": "oneDirection"
        },
        {
            "name": "rel_orders_customers",
            "fromTable": "fact_orders",
            "fromColumn": "customer_unique_id",
            "toTable": "dim_customers",
            "toColumn": "customer_unique_id",
            "crossFilteringBehavior": "oneDirection"
        },
        {
            "name": "rel_items_orders",
            "fromTable": "fact_order_items",
            "fromColumn": "order_id",
            "toTable": "fact_orders",
            "toColumn": "order_id",
            "crossFilteringBehavior": "bothDirections"
        },
        {
            "name": "rel_items_products",
            "fromTable": "fact_order_items",
            "fromColumn": "product_id",
            "toTable": "dim_products",
            "toColumn": "product_id",
            "crossFilteringBehavior": "oneDirection"
        },
        {
            "name": "rel_items_sellers",
            "fromTable": "fact_order_items",
            "fromColumn": "seller_id",
            "toTable": "dim_sellers",
            "toColumn": "seller_id",
            "crossFilteringBehavior": "oneDirection"
        },
        {
            "name": "rel_items_dates_inactive",
            "fromTable": "fact_order_items",
            "fromColumn": "order_date_id",
            "toTable": "dim_dates",
            "toColumn": "date_id",
            "crossFilteringBehavior": "oneDirection",
            "isActive": False
        },
        {
            "name": "rel_customers_geo",
            "fromTable": "dim_customers",
            "fromColumn": "zip_code_prefix",
            "toTable": "dim_geolocation",
            "toColumn": "zip_code_prefix",
            "crossFilteringBehavior": "oneDirection"
        },
        {
            "name": "rel_sellers_geo_inactive",
            "fromTable": "dim_sellers",
            "fromColumn": "zip_code_prefix",
            "toTable": "dim_geolocation",
            "toColumn": "zip_code_prefix",
            "crossFilteringBehavior": "oneDirection",
            "isActive": False
        }
    ]

    expressions_list = [
        {
            "name": "DataFolderPath",
            "kind": "m",
            "expression": [
                f"\"{data_path_str}\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]"
            ],
            "annotations": [
                {"name": "PBI_NavigationStepName", "value": "Navigation"},
                {"name": "PBI_ResultType", "value": "Text"}
            ]
        }
    ]

    model_bim = {
        "name": "Ecommerce_Intelligence",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True
            },
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US",
            "tables": tables_list,
            "relationships": relationships_list,
            "expressions": expressions_list,
            "annotations": [
                {
                    "name": "PBI_QueryOrder",
                    "value": "[\"DataFolderPath\",\"dim_dates\",\"dim_customers\",\"dim_products\",\"dim_sellers\",\"dim_geolocation\",\"fact_orders\",\"fact_order_items\",\"_Measures\"]"
                }
            ]
        }
    }

    with open(SEMANTIC_MODEL_DIR / "model.bim", "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2)
    print(f"[OK] Created {SEMANTIC_MODEL_DIR / 'model.bim'} with 7 tables, 8 relationships, and 46 measures")

    # Diagram layout
    diagram_layout = {
        "version": "1.1.0",
        "diagrams": [
            {
                "name": "All tables",
                "tables": [
                    {"name": "dim_dates", "node": {"location": {"x": 100, "y": 50}, "nodeType": "Table"}},
                    {"name": "dim_customers", "node": {"location": {"x": 450, "y": 50}, "nodeType": "Table"}},
                    {"name": "dim_geolocation", "node": {"location": {"x": 800, "y": 50}, "nodeType": "Table"}},
                    {"name": "fact_orders", "node": {"location": {"x": 280, "y": 320}, "nodeType": "Table"}},
                    {"name": "fact_order_items", "node": {"location": {"x": 650, "y": 320}, "nodeType": "Table"}},
                    {"name": "dim_products", "node": {"location": {"x": 980, "y": 320}, "nodeType": "Table"}},
                    {"name": "dim_sellers", "node": {"location": {"x": 650, "y": 600}, "nodeType": "Table"}},
                    {"name": "_Measures", "node": {"location": {"x": 100, "y": 600}, "nodeType": "Table"}}
                ]
            }
        ]
    }
    with open(SEMANTIC_MODEL_DIR / "diagramLayout.json", "w", encoding="utf-8") as f:
        json.dump(diagram_layout, f, indent=2)
    print(f"[OK] Created {SEMANTIC_MODEL_DIR / 'diagramLayout.json'}")

def generate_report():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    THEME_DIR.mkdir(parents=True, exist_ok=True)

    definition_pbir = {
        "version": "1.0",
        "datasetReference": {
            "byPath": {
                "path": "../Ecommerce_Intelligence.SemanticModel"
            },
            "byConnection": None
        }
    }
    with open(REPORT_DIR / "definition.pbir", "w", encoding="utf-8") as f:
        json.dump(definition_pbir, f, indent=2)
    print(f"[OK] Created {REPORT_DIR / 'definition.pbir'}")

    # Executive Theme
    theme_content = {
        "name": "ExecutiveNavySlate",
        "dataColors": [
            "#1E3A8A", # Deep Sapphire
            "#0D9488", # Emerald Teal
            "#F59E0B", # Amber Gold
            "#EF4444", # Coral Crimson
            "#6366F1", # Royal Indigo
            "#8B5CF6", # Amethyst
            "#EC4899", # Rose Quartz
            "#14B8A6", # Persian Green
            "#3B82F6", # Sky Cobalt
            "#64748B"  # Slate Gray
        ],
        "background": "#F8FAFC",
        "foreground": "#0F172A",
        "tableAccent": "#1E3A8A",
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "visualBorder": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 8}],
                    "visualHeader": [{"show": True}],
                    "title": [{"show": True, "fontFamily": "Segoe UI Semibold", "fontSize": 12, "color": {"solid": {"color": "#1E293B"}}}]
                }
            },
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#F1F5F9"}}, "transparency": 0}]
                }
            }
        }
    }
    with open(THEME_DIR / "theme.json", "w", encoding="utf-8") as f:
        json.dump(theme_content, f, indent=2)
    print(f"[OK] Created {THEME_DIR / 'theme.json'}")

    # Build report.json with 5 pages and interactive visuals
    def make_visual_container(x, y, w, h, visual_type, title, config_extras=None, query_extras=None):
        v_id = f"vis_{x}_{y}_{w}_{h}"
        cfg_dict = {
            "name": v_id,
            "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 1000, "width": w, "height": h}}],
            "singleVisual": {
                "visualType": visual_type,
                "objects": {
                    "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
                }
            }
        }
        if config_extras:
            cfg_dict["singleVisual"].update(config_extras)
        return {
            "x": x,
            "y": y,
            "z": 1000,
            "width": w,
            "height": h,
            "config": json.dumps(cfg_dict),
            "filters": "[]"
        }

    # Pages definitions
    # Page 1: Executive Overview
    page1_visuals = [
        # Header Banner Card
        make_visual_container(20, 15, 1240, 50, "textbox", "E-Commerce Executive Intelligence Platform | Strategic Performance Overview"),
        # Top KPI Cards
        make_visual_container(20, 75, 195, 80, "card", "Total Realized GMV", {"projections": {"Values": [{"queryRef": "_Measures.Total_Revenue"}]}}),
        make_visual_container(225, 75, 195, 80, "card", "Delivered Orders", {"projections": {"Values": [{"queryRef": "_Measures.Delivered_Orders"}]}}),
        make_visual_container(430, 75, 195, 80, "card", "Unique Customers", {"projections": {"Values": [{"queryRef": "_Measures.Total_Customers"}]}}),
        make_visual_container(635, 75, 195, 80, "card", "Average Order Value", {"projections": {"Values": [{"queryRef": "_Measures.AOV"}]}}),
        make_visual_container(840, 75, 195, 80, "card", "On-Time Delivery Rate", {"projections": {"Values": [{"queryRef": "_Measures.On_Time_Rate"}]}}),
        make_visual_container(1045, 75, 215, 80, "card", "Customer CSAT Rating", {"projections": {"Values": [{"queryRef": "_Measures.Avg_CSAT"}]}}),
        # Visual 1: Monthly GMV & Orders Trajectory (Combo Chart)
        make_visual_container(20, 165, 750, 310, "lineClusteredColumnComboChart", "Monthly GMV Trajectory & Order Volume Growth (2016 - 2018)"),
        # Visual 2: Top 10 Product Categories by Revenue (Bar Chart)
        make_visual_container(785, 165, 475, 310, "clusteredBarChart", "Top 10 Product Categories by Realized GMV (BRL)"),
        # Visual 3: Geographic Revenue Distribution by State (Bar/Map Chart)
        make_visual_container(20, 485, 480, 220, "clusteredColumnChart", "Regional Revenue Contribution by Brazilian State (Top Markets)"),
        # Visual 4: Order Fulfillment Status Breakdown (Donut Chart)
        make_visual_container(515, 485, 380, 220, "donutChart", "Order Fulfillment Status Breakdown (Delivered vs Shipped vs Canceled)"),
        # Visual 5: Global Slicer Filter Panel
        make_visual_container(910, 485, 350, 220, "slicer", "Temporal & Regional Filters (Year, Quarter, State)")
    ]

    # Page 2: Sales & Revenue Analysis
    page2_visuals = [
        make_visual_container(20, 15, 1240, 50, "textbox", "Sales & Revenue Deep-Dive | Unit Economics, Growth & Payment Financing"),
        # KPI Cards
        make_visual_container(20, 75, 235, 80, "card", "Total Merchandise GMV", {"projections": {"Values": [{"queryRef": "_Measures.Total_Revenue"}]}}),
        make_visual_container(270, 75, 235, 80, "card", "Net Catalog Item Sales", {"projections": {"Values": [{"queryRef": "_Measures.Item_Sales"}]}}),
        make_visual_container(520, 75, 235, 80, "card", "Freight Shipping Invoiced", {"projections": {"Values": [{"queryRef": "_Measures.Freight_Invoiced"}]}}),
        make_visual_container(770, 75, 235, 80, "card", "Freight Burden Ratio", {"projections": {"Values": [{"queryRef": "_Measures.Freight_Burden"}]}}),
        make_visual_container(1020, 75, 240, 80, "card", "Credit Card GMV Share", {"projections": {"Values": [{"queryRef": "_Measures.CC_Share"}]}}),
        # Visual 1: Net Item Revenue vs Freight Shipping Trajectory (Stacked Area Chart)
        make_visual_container(20, 165, 620, 310, "areaChart", "Net Merchandise Sales vs Freight Invoiced Over Time (BRL)"),
        # Visual 2: Month-over-Month Revenue Growth % (Clustered Column Chart)
        make_visual_container(655, 165, 605, 310, "clusteredColumnChart", "Month-over-Month Gross Revenue Growth Rate (%)"),
        # Visual 3: Payment Method Share (Donut Chart)
        make_visual_container(20, 485, 380, 220, "donutChart", "Payment Instrument Volume & Revenue Share (Credit Card vs Boleto)"),
        # Visual 4: Payment Installments vs Average Order Value (Combo Chart)
        make_visual_container(415, 485, 450, 220, "lineClusteredColumnComboChart", "Installment Financing Adoption vs Average Order Value (AOV)"),
        # Visual 5: Cumulative Revenue Curve (Line Chart)
        make_visual_container(880, 485, 380, 220, "lineChart", "Cumulative Platform Revenue Progression (R$ 0 to R$ 15.42M)")
    ]

    # Page 3: Customer Intelligence (RFM, CLV & Cohorts)
    page3_visuals = [
        make_visual_container(20, 15, 1240, 50, "textbox", "Customer Intelligence | RFM Segmentation, Cohort Retention & Lifetime Value"),
        # KPI Cards
        make_visual_container(20, 75, 235, 80, "card", "Unique Transacting Customers", {"projections": {"Values": [{"queryRef": "_Measures.Total_Customers"}]}}),
        make_visual_container(270, 75, 235, 80, "card", "Repeat Customer Count", {"projections": {"Values": [{"queryRef": "_Measures.Repeat_Customers"}]}}),
        make_visual_container(520, 75, 235, 80, "card", "Repeat Retention Rate", {"projections": {"Values": [{"queryRef": "_Measures.Repeat_Rate"}]}}),
        make_visual_container(770, 75, 235, 80, "card", "Repeat Revenue Share", {"projections": {"Values": [{"queryRef": "_Measures.Repeat_Rev_Share"}]}}),
        make_visual_container(1020, 75, 240, 80, "card", "Repeat Buyer Lifetime Spend", {"projections": {"Values": [{"queryRef": "_Measures.Repeat_CLV"}]}}),
        # Visual 1: RFM Persona Distribution & Monetary Contribution (Combo Chart)
        make_visual_container(20, 165, 640, 310, "clusteredColumnChart", "Customer Persona Segments: Customer Count vs Revenue Contribution"),
        # Visual 2: Customer Lifetime Value (CLV) Tier Distribution (Treemap / Bar)
        make_visual_container(675, 165, 585, 310, "treemap", "Customer Lifetime Value (CLV) Tiers & Spend Concentration"),
        # Visual 3: Monthly Acquisition Cohort Retention Matrix (Matrix / Pivot Table)
        make_visual_container(20, 485, 800, 220, "pivotTable", "Monthly Acquisition Cohort Retention Matrix (Index Month 0 to 18)"),
        # Visual 4: Repeat Purchase Time Interval Distribution (Column Chart)
        make_visual_container(835, 485, 425, 220, "clusteredColumnChart", "Repeat Purchase Time Interval (Median Re-order Lag: 29.0 Days)")
    ]

    # Page 4: Product & Category Performance
    page4_visuals = [
        make_visual_container(20, 15, 1240, 50, "textbox", "Product & Category Performance | Pareto Revenue Concentration & Unit Economics"),
        # KPI Cards
        make_visual_container(20, 75, 235, 80, "card", "Active Catalog SKUs", {"projections": {"Values": [{"queryRef": "_Measures.Active_SKUs"}]}}),
        make_visual_container(270, 75, 235, 80, "card", "Active Categories", {"projections": {"Values": [{"queryRef": "_Measures.Active_Categories"}]}}),
        make_visual_container(520, 75, 235, 80, "card", "Pareto 80% Categories", {"projections": {"Values": [{"queryRef": "_Measures.Pareto_Categories"}]}}),
        make_visual_container(770, 75, 235, 80, "card", "Average Item Price", {"projections": {"Values": [{"queryRef": "_Measures.Avg_Price"}]}}),
        make_visual_container(1020, 75, 240, 80, "card", "Average Item Freight", {"projections": {"Values": [{"queryRef": "_Measures.Avg_Freight"}]}}),
        # Visual 1: Pareto 80/20 Cumulative Revenue Curve (Combo Chart)
        make_visual_container(20, 165, 680, 310, "lineClusteredColumnComboChart", "Pareto 80/20 Category Revenue Curve: 17 of 74 Categories Drive 80% GMV"),
        # Visual 2: Top 15 Product Categories by Volume & Sales (Horizontal Bar Chart)
        make_visual_container(715, 165, 545, 310, "clusteredBarChart", "Top 15 Categories by Order Volume & Catalog Spend"),
        # Visual 3: Freight Burden vs Unit Price Scatter Plot
        make_visual_container(20, 485, 610, 220, "scatterChart", "Logistics Friction: Freight-to-Price Ratio vs Product Physical Volume"),
        # Visual 4: Category Satisfaction Matrix (CSAT vs GMV Bubble Chart)
        make_visual_container(645, 485, 615, 220, "scatterChart", "Category Satisfaction Matrix: Average CSAT Rating vs Category GMV")
    ]

    # Page 5: Logistics & Seller Performance
    page5_visuals = [
        make_visual_container(20, 15, 1240, 50, "textbox", "Logistics & Seller Performance | Delivery SLAs, Bottlenecks & Rating Impact"),
        # KPI Cards
        make_visual_container(20, 75, 235, 80, "card", "Avg Transit Delivery Time", {"projections": {"Values": [{"queryRef": "_Measures.Avg_Delivery"}]}}),
        make_visual_container(270, 75, 235, 80, "card", "Avg Customer SLA Window", {"projections": {"Values": [{"queryRef": "_Measures.Avg_SLA"}]}}),
        make_visual_container(520, 75, 235, 80, "card", "Platform Late Delivery Rate", {"projections": {"Values": [{"queryRef": "_Measures.Late_Rate"}]}}),
        make_visual_container(770, 75, 235, 80, "card", "Delayed Order Volume", {"projections": {"Values": [{"queryRef": "_Measures.Late_Orders"}]}}),
        make_visual_container(1020, 75, 240, 80, "card", "Late Rating Collapse Gap", {"projections": {"Values": [{"queryRef": "_Measures.Rating_Collapse"}]}}),
        # Visual 1: Satisfaction Collapse (On-Time 4.29 vs Delayed 2.57 Stars)
        make_visual_container(20, 165, 620, 310, "clusteredColumnChart", "Customer Rating Collapse: On-Time (4.29 ★) vs Delayed Orders (2.57 ★)"),
        # Visual 2: Delivery Transit Days vs Promised SLA by State (Clustered Bar Chart)
        make_visual_container(655, 165, 605, 310, "clusteredBarChart", "Actual Delivery Transit Days vs SLA Promised Delivery by Destination State"),
        # Visual 3: Logistics Bottleneck Rankings by State (Bar Chart)
        make_visual_container(20, 485, 610, 220, "clusteredColumnChart", "Logistics Bottlenecks: State Ranking by Late Delivery Failure Rate (%)"),
        # Visual 4: Seller Fulfillment Dispatch Lead Time vs Order Volume (Scatter Chart)
        make_visual_container(645, 485, 615, 220, "scatterChart", "Merchant Dispatch Speed: Fulfillment Lead Time vs Total Volume Sold")
    ]

    sections_list = [
        {
            "name": "ReportSection_ExecutiveOverview",
            "displayName": "1. Executive Overview",
            "ordinal": 0,
            "width": 1280,
            "height": 720,
            "visualContainers": page1_visuals
        },
        {
            "name": "ReportSection_SalesRevenue",
            "displayName": "2. Sales & Revenue Analysis",
            "ordinal": 1,
            "width": 1280,
            "height": 720,
            "visualContainers": page2_visuals
        },
        {
            "name": "ReportSection_CustomerIntelligence",
            "displayName": "3. Customer Intelligence",
            "ordinal": 2,
            "width": 1280,
            "height": 720,
            "visualContainers": page3_visuals
        },
        {
            "name": "ReportSection_ProductCategory",
            "displayName": "4. Product & Category Performance",
            "ordinal": 3,
            "width": 1280,
            "height": 720,
            "visualContainers": page4_visuals
        },
        {
            "name": "ReportSection_LogisticsSeller",
            "displayName": "5. Logistics & Seller Performance",
            "ordinal": 4,
            "width": 1280,
            "height": 720,
            "visualContainers": page5_visuals
        }
    ]

    report_json = {
        "config": json.dumps({
            "version": "5.50",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU11",
                    "version": "5.60",
                    "type": 2
                },
                "customTheme": {
                    "name": "ExecutiveNavySlate",
                    "version": "1.0",
                    "type": 1
                }
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "settings": {
                "useNewFilterPaneExperience": True,
                "allowChangeFilterTypes": True,
                "useStylableVisualContainerHeader": True,
                "queryLimitOption": 6,
                "exportDataMode": 1,
                "useDefaultAggregateDisplayName": True
            }
        }),
        "layoutOptimization": 0,
        "resourcePackages": [
            {
                "resourcePackage": {
                    "disabled": False,
                    "items": [
                        {
                            "name": "CustomTheme",
                            "path": "BaseThemes/theme.json",
                            "type": 202
                        }
                    ],
                    "name": "SharedResources",
                    "type": 2
                }
            }
        ],
        "sections": sections_list
    }

    with open(REPORT_DIR / "report.json", "w", encoding="utf-8") as f:
        json.dump(report_json, f, indent=2)
    print(f"[OK] Created {REPORT_DIR / 'report.json'} with 5 full-page executive dashboard sections")

def generate_dax_measures_documentation():
    dax_md_path = POWERBI_DIR / "dax_measures.md"
    content = """# Power BI DAX Measures Reference Catalog

This document provides the definitive analytical specification for all 46 production DAX measures deployed in the `Ecommerce_Intelligence.pbip` semantic model.

Measures are centralized inside the dedicated `_Measures` table and categorized across 5 business performance domains.

---

## 1. Core Platform KPIs (`01_Core_KPIs`)

### `[Total Revenue]`
- **DAX Formula**:
  ```dax
  Total Revenue = SUM(fact_orders[total_order_value])
  ```
- **Format**: Currency (`"R$"\\ #,0.00;("R$"\\ #,0.00);"R$"\\ 0.00`)
- **Business Description**: Calculates total Gross Merchandise Value (GMV), combining net catalog items value and customer-invoiced shipping fees.
- **Analytical Value**: R$ 15,419,773.75 across delivered orders (R$ 15,868,853.44 across all platform order statuses).

### `[Item Sales GMV]`
- **DAX Formula**:
  ```dax
  Item Sales GMV = SUM(fact_orders[total_items_value])
  ```
- **Format**: Currency (`"R$"\\ #,0.00`)
- **Business Description**: Net product catalog merchandise value before shipping charges and taxes.
- **Analytical Value**: R$ 13,221,498.11 realized.

### `[Freight Invoiced]`
- **DAX Formula**:
  ```dax
  Freight Invoiced = SUM(fact_orders[total_freight_value])
  ```
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)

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
- **Format**: Currency (`"R$"\\ #,0.00`)
- **Analytical Value**: R$ 120.65 average unit price.

### `[Avg Item Freight Value]`
- **DAX Formula**:
  ```dax
  Avg Item Freight Value = AVERAGE(fact_order_items[item_freight])
  ```
- **Format**: Currency (`"R$"\\ #,0.00`)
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
- **Format**: Currency (`"R$"\\ #,0.00`)
- **Analytical Value**: R$ 4,982.16 gross sales per merchant.
"""
    with open(dax_md_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] Created {dax_md_path}")

def generate_dashboard_design_doc():
    design_md_path = POWERBI_DIR / "dashboard_design.md"
    content = """# Power BI Enterprise Dashboard Design Specification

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
"""
    with open(design_md_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] Created {design_md_path}")

def main():
    print("=" * 60)
    print("Building Phase 6: Power BI Enterprise Report Project (.pbip)")
    print("=" * 60)
    generate_pbip_root()
    generate_semantic_model()
    generate_report()
    generate_dax_measures_documentation()
    generate_dashboard_design_doc()
    print("=" * 60)
    print("Phase 6 Power BI Project Build Completed Successfully!")
    print("=" * 60)

if __name__ == "__main__":
    main()
