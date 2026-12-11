# Data Analyst & BI Engineering Learning Guide

This guide accompanies the **Sales Performance & Business Intelligence Dashboard** and explains the architecture, analytical methods, SQL techniques, business metrics, and how to present this project in a Data Analyst interview.

---

## 1. Why Each Technology Is Used

| Technology | Role in This Project | Why Industry Teams Choose It |
|---|---|---|
| **Python** | Core glue language for generation, ETL, SQL loading, and web UI | Dominant language across data analytics, automation, and ML workflows. |
| **Pandas** | Tabular ETL, cleaning, deduplication, `groupby` aggregations, cohort joins | Industry standard for structured in-memory data manipulation. |
| **NumPy** | Vectorized conditional logic (`np.select`, `np.where`) and random sampling | Fast C-backed numerical computation avoiding slow Python loops. |
| **SQLite & SQL** | Relational storage (`customers`, `products`, `locations`, `orders`) and BI queries | Zero-config relational database ideal for demonstrating joins, CTEs, and window functions locally. |
| **Plotly** | Interactive charts (choropleths, combo dual-axis bars, scatter matrices) | Hover tooltips, zoom/pan, and clean corporate styling out of the box. |
| **Streamlit** | Multi-page reactive web dashboard with sidebar filters and CSV downloads | Rapidly turns Python analytics pipelines into stakeholder-ready BI apps without frontend boilerplate. |
| **OpenPyXL / CSV** | Raw Excel workbook export (with metadata sheet) and flat-file CSV exchange | Stakeholders regularly request Excel/CSV deliverables alongside dashboards. |

---

## 2. What Each Python File Does

- **`data_generator.py`**: Programmatically builds 6,000 synthetic B2B/retail order line items with realistic business patterns (Q4 seasonality, weekday bias, VIP vs. one-time cohorts, high-margin Technology/Accessories, loss-making Furniture discounts, and declining legacy SKUs) plus ~45 duplicates and ~70 isolated nulls so cleaning can be demonstrated authentically.
- **`data_cleaning.py`**: Validates all 18 required columns, strips string whitespace, parses dates, drops unrecoverable rows, imputes missing `Discount` (`0.0`), `Payment Method` (mode), and `City` (State mode), removes duplicate `(Order ID, Product Name)` records, recalculates `Sales` and `Profit`, and outputs a structured `CleaningReport`.
- **`database.py`**: Normalizes the flat table into 3 dimension tables (`customers`, `products`, `locations`), 1 fact table (`orders`) with foreign-key constraints and indexes, and a master analytical view (`v_sales_master`). Parses and runs all 16 queries from `sql_queries.sql`.
- **`analysis.py`**: Houses the KPI engine, global filter logic (`apply_filters`), Pandas time-series/cohort/geographic aggregations, Plotly figure builders, automated insight detection (`generate_business_insights`), and HTML chart exporter.
- **`app.py`**: The Streamlit presentation layer rendering the 6 BI pages, custom CSS KPI cards, sidebar filters, CSV download button, and live SQL Query Explorer.

---

## 3. Important Pandas Functions Used

1. **`pd.to_datetime()` & `.dt` accessor** (`analysis.py`, `data_cleaning.py`):
   Converts string dates to `datetime64`, enabling `.dt.to_period("M")`, `.dt.day_name()`, and clean date-range filtering.
2. **`groupby(..., as_index=False).agg(...)`**:
   Computes multi-metric summaries in one pass—for example, simultaneous `sum` of Sales/Profit, `nunique` of Order IDs, and `mean` of Discount.
3. **`pct_change()`**:
   Calculates Period-over-Period sales growth percentage across Daily, Monthly, Quarterly, and Yearly aggregations.
4. **`np.where()` & `np.select()`**:
   Vectorized conditional bucketing—used to classify `VIP / Mid-Tier / Standard` customer segments and `New vs. Returning` cohorts without slow `.apply()` row loops.
5. **`drop_duplicates(subset=["Order ID", "Product Name"])`**:
   Prevents inflated revenue by deduplicating line items even when an isolated field like `City` or `Discount` differed before imputation.
6. **`merge(..., how="left")`**:
   Joins first-ever customer order months back onto filtered transactions so "New vs. Returning" customer classification remains accurate under any date filter.
7. **`fillna()` & `clip()`**:
   Safely imputes missing values (like State-level modal city mapping via `.map()`) and bounds discounts to valid `[0.0, 0.9]` business ranges.

---

## 4. SQL Queries & Their Purpose (`sql_queries.sql`)

All 16 queries run against the normalized schema in `data/sales_bi.db`:

- **Queries 01–02 (Executive & Monthly Rollups):** `SUM`, `COUNT(DISTINCT)`, `STRFTIME`, `GROUP BY`, `ORDER BY` for headline KPIs and monthly P&L trends.
- **Queries 03–04 (Window Functions — Momentum & YTD):** Uses `LAG() OVER (ORDER BY year_month)` for Month-over-Month growth % and `SUM() OVER (PARTITION BY sales_year ORDER BY year_month)` for running Year-to-Date totals.
- **Queries 05–07 (Customer Analytics):** `INNER JOIN`, `WITH` CTEs, `CASE WHEN`, and subqueries to rank Top 10 VIP accounts, segment spend tiers, and quantify repeat vs. one-time retention.
- **Queries 08–10 (Product & Category Profitability):** `RANK()` and `DENSE_RANK()` window functions plus `CASE WHEN` flags to isolate Top 5 / Bottom 5 products and flag loss-making subcategories.
- **Queries 11–12 (Geographic Performance):** `PARTITION BY region` ranking states within each region and identifying top metropolitan cities by AOV.
- **Queries 13–16 (Operational Diagnostics):** `CASE WHEN` discount bands showing margin erosion above 20% discount, weekday vs. weekend splits, scalar/nested subqueries for above-average orders, and `SUM(SUM(sales)) OVER ()` for payment share %.

---

## 5. Core Business Metrics & Formulas

- **Total Revenue (Net Sales):**
  $$\text{Sales} = \text{Quantity} \times \text{Unit Price} \times (1 - \text{Discount})$$
- **Total Profit:**
  $$\text{Profit} = \text{Sales} - \text{Cost}$$
- **Profit Margin (%):**
  $$\text{Profit Margin \%} = \frac{\sum \text{Profit}}{\sum \text{Sales}} \times 100$$
- **Average Order Value (AOV):**
  $$\text{AOV} = \frac{\sum \text{Sales}}{\text{Count of Distinct Order IDs}}$$
  *(Note: Using distinct `Order ID` rather than row count avoids undercounting AOV on multi-item orders.)*
- **Period-over-Period Sales Growth (%):**
  $$\text{Growth \%} = \frac{\text{Revenue}_t - \text{Revenue}_{t-1}}{\text{Revenue}_{t-1}} \times 100$$
- **Repeat Purchase Rate (%):**
  $$\text{Repeat Rate \%} = \frac{\text{Customers with } \ge 2 \text{ Distinct Orders}}{\text{Total Distinct Customers}} \times 100$$

---

## 6. How to Explain This Project in a Data Analyst Interview

Use the **STAR + Architecture** structure (60–90 seconds):

1. **Problem & Goal:**
   *"I built an end-to-end Sales Performance & BI Dashboard to help leadership monitor revenue, uncover margin leaks, and spot customer retention risks across 6,000+ multi-year transactions."*
2. **Data & Engineering Rigor:**
   *"Instead of plugging raw CSVs straight into charts, I built a Python cleaning pipeline that handles missing values using state-level modal imputation, removes duplicate order line items, and enforces formula integrity before loading a normalized 4-table SQLite star-like schema."*
3. **Analytical Highlights (SQL & Pandas):**
   *"I wrote 16 SQL queries using CTEs and window functions (`LAG`, `RANK`, `SUM OVER`) alongside Pandas cohort logic that tracks New vs. Returning customers against their true first-ever purchase date."*
4. **Actionable Business Impact:**
   *"The automated Business Insights module flagged that heavy discounting (>25%) in Furniture—specifically Tables and Bookcases—turned the category net-negative despite strong top-line sales, while ~18% of high-value buyers hadn't ordered in 120+ days. From that, I surfaced concrete recommendations to cap discounts and trigger VIP win-back outreach."*
5. **Follow-Up Readiness:**
   Be ready to explain why you separated line-item rows from `COUNT(DISTINCT order_id)` for AOV, how you prevented data leakage in `New vs. Returning` cohorts, and how you tested financial accuracy with `pytest`.

