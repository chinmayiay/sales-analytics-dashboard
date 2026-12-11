-- ============================================================================
-- Sales Performance & Business Intelligence Dashboard - SQL Analytics Library
-- Dialect: SQLite 3
-- Schema: customers, products, locations, orders, and view v_sales_master
-- Note: Synthetic sample data for BI portfolio demonstration.
-- ============================================================================

-- Query 01: Executive KPI Summary
-- Purpose: Compute high-level revenue, profit, orders, customers, AOV, and margin.
SELECT
    ROUND(SUM(o.sales), 2) AS total_revenue,
    ROUND(SUM(o.cost), 2) AS total_cost,
    ROUND(SUM(o.profit), 2) AS total_profit,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT o.customer_id) AS total_customers,
    ROUND(SUM(o.sales) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_value,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct
FROM orders o;

-- Query 02: Monthly Revenue, Profit, and Order Volume
-- Purpose: Track monthly sales performance and profitability over time.
SELECT
    STRFTIME('%Y-%m', o.order_date) AS year_month,
    COUNT(DISTINCT o.order_id) AS order_count,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.sales), 2) AS monthly_revenue,
    ROUND(SUM(o.profit), 2) AS monthly_profit,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct
FROM orders o
GROUP BY STRFTIME('%Y-%m', o.order_date)
ORDER BY year_month ASC;

-- Query 03: Monthly Revenue Growth (MoM %) Using Window Function (LAG)
-- Purpose: Measure month-over-month sales momentum and detect slowdowns.
WITH monthly_sales AS (
    SELECT
        STRFTIME('%Y-%m', order_date) AS year_month,
        ROUND(SUM(sales), 2) AS revenue
    FROM orders
    GROUP BY STRFTIME('%Y-%m', order_date)
)
SELECT
    year_month,
    revenue,
    LAG(revenue) OVER (ORDER BY year_month) AS prev_month_revenue,
    ROUND(
        100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
        / NULLIF(LAG(revenue) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY year_month ASC;

-- Query 04: Cumulative Running Revenue by Year (Window Function)
-- Purpose: Track year-to-date cumulative revenue progression across years.
WITH monthly_rev AS (
    SELECT
        STRFTIME('%Y', order_date) AS sales_year,
        STRFTIME('%Y-%m', order_date) AS year_month,
        ROUND(SUM(sales), 2) AS monthly_revenue
    FROM orders
    GROUP BY STRFTIME('%Y', order_date), STRFTIME('%Y-%m', order_date)
)
SELECT
    sales_year,
    year_month,
    monthly_revenue,
    ROUND(
        SUM(monthly_revenue) OVER (
            PARTITION BY sales_year
            ORDER BY year_month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS ytd_cumulative_revenue
FROM monthly_rev
ORDER BY year_month ASC;

-- Query 05: Top 10 Customers by Total Revenue (JOIN + GROUP BY + ORDER BY)
-- Purpose: Identify highest-value accounts for VIP retention and account management.
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.quantity) AS total_units,
    ROUND(SUM(o.sales), 2) AS total_revenue,
    ROUND(SUM(o.profit), 2) AS total_profit,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name
ORDER BY total_revenue DESC
LIMIT 10;

-- Query 06: Customer Spend Segmentation (CTE + CASE WHEN)
-- Purpose: Group customers into High, Medium, and Low value tiers.
WITH customer_totals AS (
    SELECT
        c.customer_id,
        c.customer_name,
        COUNT(DISTINCT o.order_id) AS order_count,
        ROUND(SUM(o.sales), 2) AS lifetime_revenue,
        ROUND(SUM(o.profit), 2) AS lifetime_profit
    FROM orders o
    INNER JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_id, c.customer_name
)
SELECT
    CASE
        WHEN lifetime_revenue >= 6000 THEN 'VIP (>$6,000)'
        WHEN lifetime_revenue >= 2000 THEN 'Mid-Tier ($2,000-$5,999)'
        ELSE 'Standard (<$2,000)'
    END AS customer_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(order_count), 2) AS avg_orders_per_customer,
    ROUND(SUM(lifetime_revenue), 2) AS segment_revenue,
    ROUND(SUM(lifetime_profit), 2) AS segment_profit
FROM customer_totals
GROUP BY customer_segment
ORDER BY segment_revenue DESC;

-- Query 07: Repeat vs One-Time Customer Retention Breakdown (Subquery + CASE WHEN)
-- Purpose: Quantify customer retention vs single-purchase churn exposure.
SELECT
    CASE
        WHEN cust_orders.order_count = 1 THEN 'One-Time Buyer'
        WHEN cust_orders.order_count BETWEEN 2 AND 4 THEN 'Repeat Buyer (2-4 Orders)'
        ELSE 'Loyal Buyer (5+ Orders)'
    END AS retention_tier,
    COUNT(*) AS customers,
    ROUND(SUM(cust_orders.total_sales), 2) AS total_sales,
    ROUND(AVG(cust_orders.total_sales), 2) AS avg_customer_ltv
FROM (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(sales) AS total_sales
    FROM orders
    GROUP BY customer_id
) AS cust_orders
GROUP BY retention_tier
ORDER BY total_sales DESC;

-- Query 08: Product Profitability and Margin Ranking (JOIN + Window RANK)
-- Purpose: Rank every product by net profit to spotlight top performers and drags.
SELECT
    p.product_name,
    p.category,
    p.subcategory,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct,
    RANK() OVER (ORDER BY SUM(o.profit) DESC) AS profit_rank
FROM orders o
INNER JOIN products p ON o.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category, p.subcategory
ORDER BY profit_rank ASC;

-- Query 09: Top 5 and Bottom 5 Products by Profit (CTE + Window DENSE_RANK)
-- Purpose: Isolate best and worst profit contributors in a single result set.
WITH ranked_products AS (
    SELECT
        p.product_name,
        p.category,
        ROUND(SUM(o.sales), 2) AS total_sales,
        ROUND(SUM(o.profit), 2) AS total_profit,
        DENSE_RANK() OVER (ORDER BY SUM(o.profit) DESC) AS top_rank,
        DENSE_RANK() OVER (ORDER BY SUM(o.profit) ASC) AS bottom_rank
    FROM orders o
    INNER JOIN products p ON o.product_id = p.product_id
    GROUP BY p.product_id, p.product_name, p.category
)
SELECT
    CASE WHEN top_rank <= 5 THEN 'Top 5 Profitable' ELSE 'Bottom 5 Profit' END AS performance_group,
    product_name,
    category,
    total_sales,
    total_profit
FROM ranked_products
WHERE top_rank <= 5 OR bottom_rank <= 5
ORDER BY total_profit DESC;

-- Query 10: Category & Subcategory Performance with Loss-Making Flag
-- Purpose: Identify unprofitable categories and subcategories for pricing review.
SELECT
    p.category,
    p.subcategory,
    COUNT(DISTINCT o.order_id) AS order_count,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct,
    CASE
        WHEN SUM(o.profit) < 0 THEN 'Loss-Making'
        WHEN 100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0) < 10 THEN 'Low Margin (<10%)'
        ELSE 'Healthy Margin'
    END AS profitability_status
FROM orders o
INNER JOIN products p ON o.product_id = p.product_id
GROUP BY p.category, p.subcategory
ORDER BY total_profit ASC;

-- Query 11: Regional & State Revenue Ranking Within Each Region
-- Purpose: Compare states inside each geographic region using PARTITION BY.
SELECT
    l.region,
    l.state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit,
    RANK() OVER (PARTITION BY l.region ORDER BY SUM(o.sales) DESC) AS rank_in_region
FROM orders o
INNER JOIN locations l ON o.location_id = l.location_id
GROUP BY l.region, l.state
ORDER BY l.region ASC, rank_in_region ASC;

-- Query 12: Top 15 Cities by Sales and Average Order Value
-- Purpose: Pinpoint high-performing metropolitan markets.
SELECT
    l.city,
    l.state,
    l.region,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit,
    ROUND(SUM(o.sales) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_value
FROM orders o
INNER JOIN locations l ON o.location_id = l.location_id
GROUP BY l.city, l.state, l.region
ORDER BY total_sales DESC
LIMIT 15;

-- Query 13: Discount Impact on Profit Margin (CASE WHEN Discount Bands)
-- Purpose: Quantify margin erosion as discount percentages increase.
SELECT
    CASE
        WHEN o.discount = 0 THEN 'No Discount (0%)'
        WHEN o.discount <= 0.10 THEN 'Low (1%-10%)'
        WHEN o.discount <= 0.20 THEN 'Moderate (11%-20%)'
        ELSE 'Heavy (>20%)'
    END AS discount_band,
    COUNT(*) AS line_items,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit,
    ROUND(100.0 * SUM(o.profit) / NULLIF(SUM(o.sales), 0), 2) AS profit_margin_pct
FROM orders o
GROUP BY discount_band
ORDER BY profit_margin_pct DESC;

-- Query 14: Weekday vs Weekend Sales Performance
-- Purpose: Analyze B2B/retail demand across days of the week.
SELECT
    CASE CAST(STRFTIME('%w', o.order_date) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS weekday_name,
    CASE
        WHEN CAST(STRFTIME('%w', o.order_date) AS INTEGER) IN (0, 6) THEN 'Weekend'
        ELSE 'Weekday'
    END AS day_type,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(SUM(o.profit), 2) AS total_profit
FROM orders o
GROUP BY CAST(STRFTIME('%w', o.order_date) AS INTEGER)
ORDER BY total_sales DESC;

-- Query 15: High-Value Orders Exceeding Overall Average Order Value (Subquery)
-- Purpose: Find top individual orders whose total sales exceed the global mean order size.
SELECT
    o.order_id,
    o.order_date,
    c.customer_name,
    l.region,
    ROUND(SUM(o.sales), 2) AS order_sales,
    ROUND(SUM(o.profit), 2) AS order_profit
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN locations l ON o.location_id = l.location_id
GROUP BY o.order_id, o.order_date, c.customer_name, l.region
HAVING SUM(o.sales) > (
    SELECT AVG(order_total)
    FROM (
        SELECT SUM(sales) AS order_total
        FROM orders
        GROUP BY order_id
    )
)
ORDER BY order_sales DESC
LIMIT 20;

-- Query 16: Payment Method & Revenue Share Analysis (Window SUM OVER)
-- Purpose: Inspect customer payment preferences and share of total revenue.
SELECT
    o.payment_method,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(SUM(o.sales), 2) AS total_sales,
    ROUND(
        100.0 * SUM(o.sales) / NULLIF(SUM(SUM(o.sales)) OVER (), 0),
        2
    ) AS revenue_share_pct
FROM orders o
GROUP BY o.payment_method
ORDER BY total_sales DESC;

