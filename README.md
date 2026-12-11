# Sales Performance & Business Intelligence Dashboard

An interactive, end-to-end **Business Intelligence & Sales Analytics** portfolio project built with **Python, Pandas, NumPy, SQLite, Plotly, and Streamlit**.

> **Synthetic Data Disclaimer:** All transaction records in this project are **100% synthetic sample data** generated programmatically in `data_generator.py` for portfolio demonstration and analytical learning.

---

## Key Features

- **End-to-End Data Pipeline:**
  - Generates **6,000+ realistic synthetic sales records** (CSV + multi-sheet Excel) with intentional seasonality, cohort retention behavior, declining SKUs, and margin-eroding discount patterns.
  - Cleans, deduplicates, imputes missing values, validates types, and verifies financial formulas (`data_cleaning.py`).
  - Loads data into a **normalized 4-table SQLite database** (`customers`, `products`, `locations`, `orders`) plus view `v_sales_master` (`database.py`), paired with **16 annotated analytical SQL queries** (`sql_queries.sql`).
- **6 Interactive Dashboard Pages (`app.py`):**
  1. **Executive Overview:** 6 executive KPI cards (Revenue, Profit, Orders, Customers, AOV, Profit Margin %), Monthly Revenue Trend, Revenue vs. Profit combo chart, and transactions table.
  2. **Sales Analysis:** Daily, Monthly, Quarterly, and Yearly sales granularity, period-over-period Sales Growth %, and Weekday performance.
  3. **Product Analysis:** Top 10 & Bottom 10 products (by Revenue or Profit), Category & Subcategory profitability, Quantity sold, and Revenue-vs-Profit bubble matrix.
  4. **Customer Analysis:** Spend segmentation (VIP / Mid-Tier / Standard), Repeat customer rate, New vs. Returning customer revenue, Top customers, and Purchase frequency patterns.
  5. **Regional Analysis:** US State-wise sales choropleth map, Region-wise revenue & profit, Top 15 cities, and full geographic breakdown table.
  6. **Business Insights:** Automated detection of declining products, high-profit stars, loss-making categories/subcategories, lapsed high-value retention targets, prioritized business recommendations, and a live SQL Query Explorer.
- **Global Interactivity:** Filter by Date Range, Region, Category, Product, and free-text Search; export any filtered slice directly to CSV.

---

## Project Structure

```text
sales-bi-dashboard/
├── .streamlit/
│   └── config.toml            # Clean light corporate theme (white + navy)
├── data/
│   ├── raw_sales_data.csv     # Raw synthetic dataset with controlled anomalies
│   ├── raw_sales_data.xlsx    # Multi-sheet Excel export (Sales_Orders + Notice)
│   ├── cleaned_sales_data.csv # Cleaned, validated dataset
│   └── sales_bi.db            # Normalized SQLite database
├── charts/                    # Saved interactive Plotly HTML chart snapshots
├── tests/
│   └── test_pipeline.py       # Automated pytest quality suite
├── app.py                     # Main Streamlit BI dashboard
├── data_generator.py          # Synthetic dataset generator
├── data_cleaning.py           # Cleaning, validation & audit reporting
├── database.py                # SQLite schema builder & SQL query runner
├── sql_queries.sql            # 16 practical BI SQL queries
├── analysis.py                # KPIs, Pandas/NumPy aggregations & Plotly charts
├── requirements.txt           # Python dependencies
├── README.md                  # Setup and usage documentation
└── LEARNING_GUIDE.md          # Study guide & Data Analyst interview prep
```

---

## Local Setup & Launch Instructions

1. **Navigate to the project folder:**
   ```bash
   cd /Users/chinmayiay/.gemini/antigravity/scratch/sales-bi-dashboard
   ```

2. **Create and activate a virtual environment (if not already active):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the data pipeline (optional — `app.py` also auto-bootstraps on first run):**
   ```bash
   python data_generator.py
   python data_cleaning.py
   python database.py
   ```

5. **Run automated quality checks:**
   ```bash
   pytest -v
   ```

6. **Launch the Streamlit dashboard:**
   ```bash
   streamlit run app.py
   ```
   Then open the local URL printed in your terminal (typically `http://localhost:8501`).

