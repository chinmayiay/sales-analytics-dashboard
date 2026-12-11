"""Core analytics, KPI calculations, Plotly visualizations, and automated insights.

All calculations operate on the cleaned sales dataframe and respect active
dashboard filters. Designed with a consistent navy-and-blue BI color system.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PROJECT_ROOT = Path(__file__).resolve().parent
CHARTS_DIR = PROJECT_ROOT / "charts"

# Corporate BI palette (White background, Navy primary, subtle Blue accents)
NAVY = "#0F2744"
BLUE_PRIMARY = "#1F5FA8"
BLUE_ACCENT = "#3B82F6"
BLUE_LIGHT = "#93C5FD"
BLUE_PALE = "#DBEAFE"
TEAL_POSITIVE = "#0F766E"
CRIMSON_NEGATIVE = "#DC2626"
AMBER_WARN = "#D97706"
SLATE_TEXT = "#334155"
GRID_COLOR = "#E2E8F0"

PALETTE = [NAVY, BLUE_PRIMARY, BLUE_ACCENT, "#60A5FA", "#93C5FD", "#1E3A8A"]

US_STATE_CODES = {
    "Alabama": "AL", "Arizona": "AZ", "California": "CA", "Colorado": "CO",
    "Florida": "FL", "Georgia": "GA", "Illinois": "IL", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Missouri": "MO",
    "Nevada": "NV", "New Jersey": "NJ", "New York": "NY", "North Carolina": "NC",
    "Ohio": "OH", "Oregon": "OR", "Pennsylvania": "PA", "South Carolina": "SC",
    "Tennessee": "TN", "Texas": "TX", "Virginia": "VA", "Washington": "WA",
}


def _apply_bi_layout(fig: go.Figure, title: str, height: int = 400) -> go.Figure:
    """Apply uniform clean white/navy BI styling to any Plotly figure."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=NAVY, family="Inter, sans-serif"), x=0.01),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color=SLATE_TEXT, size=12, family="Inter, sans-serif"),
        height=height,
        margin=dict(l=48, r=24, t=54, b=44),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(255,255,255,0)",
        ),
        hoverlabel=dict(bgcolor=NAVY, font_color="#FFFFFF", font_size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID_COLOR, zeroline=False)
    fig.update_yaxes(gridcolor=GRID_COLOR, linecolor=GRID_COLOR, zerolinecolor=GRID_COLOR)
    return fig


def apply_filters(
    df: pd.DataFrame,
    start_date: pd.Timestamp | None = None,
    end_date: pd.Timestamp | None = None,
    regions: list[str] | None = None,
    categories: list[str] | None = None,
    products: list[str] | None = None,
    search_query: str = "",
) -> pd.DataFrame:
    """Filter the sales dataframe by date range, dimensions, and search text."""
    filtered = df.copy()
    filtered["Order Date"] = pd.to_datetime(filtered["Order Date"])

    if start_date is not None:
        filtered = filtered[filtered["Order Date"] >= pd.Timestamp(start_date)]
    if end_date is not None:
        filtered = filtered[filtered["Order Date"] <= pd.Timestamp(end_date)]
    if regions:
        filtered = filtered[filtered["Region"].isin(regions)]
    if categories:
        filtered = filtered[filtered["Category"].isin(categories)]
    if products:
        filtered = filtered[filtered["Product Name"].isin(products)]

    query = search_query.strip().lower()
    if query:
        search_cols = [
            "Order ID",
            "Customer ID",
            "Customer Name",
            "Product Name",
            "Category",
            "Subcategory",
            "City",
            "State",
        ]
        mask = pd.Series(False, index=filtered.index)
        for col in search_cols:
            mask = mask | filtered[col].astype(str).str.lower().str.contains(query, regex=False, na=False)
        filtered = filtered[mask]

    return filtered.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Page 1: Executive Overview
# ---------------------------------------------------------------------------
def compute_executive_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute core executive KPIs from filtered sales data."""
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_profit": 0.0,
            "total_cost": 0.0,
            "total_orders": 0,
            "total_customers": 0,
            "total_units": 0,
            "avg_order_value": 0.0,
            "profit_margin_pct": 0.0,
        }

    total_revenue = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_cost = float(df["Cost"].sum())
    total_orders = int(df["Order ID"].nunique())
    total_customers = int(df["Customer ID"].nunique())
    total_units = int(df["Quantity"].sum())
    avg_order_value = total_revenue / total_orders if total_orders > 0 else 0.0
    profit_margin_pct = (total_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "total_cost": round(total_cost, 2),
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_units": total_units,
        "avg_order_value": round(avg_order_value, 2),
        "profit_margin_pct": round(profit_margin_pct, 2),
    }


def build_monthly_revenue_trend(df: pd.DataFrame) -> go.Figure:
    """Create Monthly Revenue Trend line/area chart."""
    monthly = (
        df.assign(YearMonth=df["Order Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("YearMonth", as_index=False)
        .agg(Revenue=("Sales", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("YearMonth")
    )
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly["YearMonth"],
            y=monthly["Revenue"],
            mode="lines+markers",
            name="Monthly Revenue",
            line=dict(color=BLUE_PRIMARY, width=3),
            marker=dict(size=6, color=NAVY),
            fill="tozeroy",
            fillcolor="rgba(31, 95, 168, 0.10)",
            customdata=monthly["Orders"],
            hovertemplate="<b>%{x|%b %Y}</b><br>Revenue: $%{y:,.2f}<br>Orders: %{customdata:,}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, "Monthly Revenue Trend")


def build_revenue_vs_profit_chart(df: pd.DataFrame) -> go.Figure:
    """Create Monthly Revenue vs Profit combo chart with Profit Margin %."""
    monthly = (
        df.assign(YearMonth=df["Order Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("YearMonth", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("YearMonth")
    )
    monthly["MarginPct"] = np.where(
        monthly["Revenue"] > 0, monthly["Profit"] / monthly["Revenue"] * 100.0, 0.0
    )

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly["YearMonth"],
            y=monthly["Revenue"],
            name="Revenue ($)",
            marker_color=BLUE_PRIMARY,
            hovertemplate="<b>%{x|%b %Y}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=monthly["YearMonth"],
            y=monthly["Profit"],
            name="Profit ($)",
            marker_color=BLUE_LIGHT,
            hovertemplate="<b>%{x|%b %Y}</b><br>Profit: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["YearMonth"],
            y=monthly["MarginPct"],
            name="Profit Margin (%)",
            mode="lines+markers",
            line=dict(color=NAVY, width=2.5),
            marker=dict(size=5),
            hovertemplate="<b>%{x|%b %Y}</b><br>Margin: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Amount ($)", tickprefix="$", secondary_y=False)
    fig.update_yaxes(title_text="Margin (%)", ticksuffix="%", showgrid=False, secondary_y=True)
    return _apply_bi_layout(fig, "Revenue vs Profit & Margin Trend")


# ---------------------------------------------------------------------------
# Page 2: Sales Analysis
# ---------------------------------------------------------------------------
def compute_period_sales(df: pd.DataFrame, granularity: str = "Monthly") -> pd.DataFrame:
    """Aggregate sales and period-over-period growth for Daily/Monthly/Quarterly/Yearly."""
    freq_map = {"Daily": "D", "Monthly": "M", "Quarterly": "Q", "Yearly": "Y"}
    freq = freq_map.get(granularity, "M")

    grouped = (
        df.assign(Period=df["Order Date"].dt.to_period(freq))
        .groupby("Period", as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
            Units=("Quantity", "sum"),
        )
        .sort_values("Period")
    )
    grouped["PeriodLabel"] = grouped["Period"].astype(str)
    grouped["PeriodStart"] = grouped["Period"].dt.to_timestamp()
    grouped["GrowthPct"] = grouped["Revenue"].pct_change() * 100.0
    grouped["GrowthPct"] = grouped["GrowthPct"].round(2)
    return grouped


def build_sales_period_chart(period_df: pd.DataFrame, granularity: str) -> go.Figure:
    """Render Daily, Monthly, Quarterly, or Yearly sales performance."""
    if granularity == "Daily":
        fig = go.Figure(
            go.Scatter(
                x=period_df["PeriodStart"],
                y=period_df["Revenue"],
                mode="lines",
                name="Daily Revenue",
                line=dict(color=BLUE_PRIMARY, width=1.6),
                hovertemplate="<b>%{x|%Y-%m-%d}</b><br>Sales: $%{y:,.2f}<extra></extra>",
            )
        )
    else:
        fig = go.Figure(
            go.Bar(
                x=period_df["PeriodLabel"],
                y=period_df["Revenue"],
                name=f"{granularity} Revenue",
                marker_color=BLUE_PRIMARY,
                customdata=period_df["Orders"],
                hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}<br>Orders: %{customdata:,}<extra></extra>",
            )
        )
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, f"{granularity} Sales Performance")


def build_sales_growth_chart(period_df: pd.DataFrame, granularity: str) -> go.Figure:
    """Render period-over-period sales growth percentage chart."""
    growth_df = period_df.dropna(subset=["GrowthPct"]).copy()
    colors = [
        TEAL_POSITIVE if val >= 0 else CRIMSON_NEGATIVE for val in growth_df["GrowthPct"]
    ]
    x_vals = growth_df["PeriodStart"] if granularity == "Daily" else growth_df["PeriodLabel"]
    fig = go.Figure(
        go.Bar(
            x=x_vals,
            y=growth_df["GrowthPct"],
            marker_color=colors,
            name="Growth %",
            hovertemplate="<b>%{x}</b><br>Growth: %{y:+.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(ticksuffix="%")
    return _apply_bi_layout(fig, f"{granularity} Sales Growth (%)")


def build_weekday_performance_chart(df: pd.DataFrame) -> go.Figure:
    """Compare sales and order volume across days of the week."""
    weekday_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
    ]
    wk = (
        df.assign(Weekday=df["Order Date"].dt.day_name())
        .groupby("Weekday", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
    )
    wk["Weekday"] = pd.Categorical(wk["Weekday"], categories=weekday_order, ordered=True)
    wk = wk.sort_values("Weekday")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=wk["Weekday"],
            y=wk["Revenue"],
            name="Revenue ($)",
            marker_color=NAVY,
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=wk["Weekday"],
            y=wk["Orders"],
            name="Orders",
            mode="lines+markers",
            line=dict(color=BLUE_ACCENT, width=2.5),
            hovertemplate="<b>%{x}</b><br>Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Revenue ($)", tickprefix="$", secondary_y=False)
    fig.update_yaxes(title_text="Orders", showgrid=False, secondary_y=True)
    return _apply_bi_layout(fig, "Weekday Sales & Order Volume Performance")


# ---------------------------------------------------------------------------
# Page 3: Product Analysis
# ---------------------------------------------------------------------------
def compute_product_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, quantity, and margin by product."""
    prod = (
        df.groupby(["Product Name", "Category", "Subcategory"], as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Cost=("Cost", "sum"),
            Profit=("Profit", "sum"),
            Quantity=("Quantity", "sum"),
            Orders=("Order ID", "nunique"),
            AvgDiscount=("Discount", "mean"),
        )
    )
    prod["MarginPct"] = np.where(prod["Revenue"] > 0, prod["Profit"] / prod["Revenue"] * 100.0, 0.0)
    return prod.sort_values("Revenue", ascending=False).reset_index(drop=True)


def build_top_bottom_products_chart(
    prod_df: pd.DataFrame,
    metric: str = "Revenue",
    top_n: int = 10,
    bottom: bool = False,
) -> go.Figure:
    """Plot Top N or Bottom N products by Revenue or Profit."""
    subset = (
        prod_df.sort_values(metric, ascending=True).head(top_n)
        if bottom
        else prod_df.sort_values(metric, ascending=False).head(top_n).iloc[::-1]
    )
    colors = [
        CRIMSON_NEGATIVE if val < 0 else (BLUE_PRIMARY if not bottom else BLUE_ACCENT)
        for val in subset[metric]
    ]
    title_prefix = f"Bottom {top_n}" if bottom else f"Top {top_n}"
    fig = go.Figure(
        go.Bar(
            x=subset[metric],
            y=subset["Product Name"],
            orientation="h",
            marker_color=colors,
            customdata=np.stack([subset["Category"], subset["Profit"], subset["Quantity"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b><br>Category: %{customdata[0]}<br>"
                f"{metric}: $%{{x:,.2f}}<br>"
                "Profit: $%{customdata[1]:,.2f}<br>Units Sold: %{customdata[2]:,}<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(tickprefix="$")
    return _apply_bi_layout(fig, f"{title_prefix} Products by {metric}", height=420)


def build_category_performance_chart(df: pd.DataFrame) -> go.Figure:
    """Compare Category Revenue vs Profit."""
    cat = (
        df.groupby("Category", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
        .sort_values("Revenue", ascending=False)
    )
    cat["MarginPct"] = np.where(cat["Revenue"] > 0, cat["Profit"] / cat["Revenue"] * 100.0, 0.0)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=cat["Category"],
            y=cat["Revenue"],
            name="Revenue",
            marker_color=NAVY,
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=cat["Category"],
            y=cat["Profit"],
            name="Profit",
            marker_color=[CRIMSON_NEGATIVE if p < 0 else BLUE_ACCENT for p in cat["Profit"]],
            customdata=cat["MarginPct"],
            hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<br>Margin: %{customdata:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, "Category Revenue vs Profit")


def build_subcategory_performance_chart(df: pd.DataFrame) -> go.Figure:
    """Show Subcategory profitability highlighting loss-making lines."""
    sub = (
        df.groupby(["Subcategory", "Category"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
        .sort_values("Profit", ascending=True)
    )
    colors = [CRIMSON_NEGATIVE if p < 0 else BLUE_PRIMARY for p in sub["Profit"]]
    fig = go.Figure(
        go.Bar(
            x=sub["Profit"],
            y=sub["Subcategory"],
            orientation="h",
            marker_color=colors,
            customdata=np.stack([sub["Category"], sub["Revenue"], sub["Quantity"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b> (%{customdata[0]})<br>"
                "Profit: $%{x:,.2f}<br>Revenue: $%{customdata[1]:,.2f}<br>"
                "Units: %{customdata[2]:,}<extra></extra>"
            ),
        )
    )
    fig.add_vline(x=0, line_width=1.5, line_color=NAVY)
    fig.update_xaxes(tickprefix="$")
    return _apply_bi_layout(fig, "Subcategory Profitability (Profit / Loss)", height=420)


def build_quantity_and_profitability_scatter(prod_df: pd.DataFrame) -> go.Figure:
    """Scatter plot of Revenue vs Profit sized by Quantity Sold across Categories."""
    fig = px.scatter(
        prod_df,
        x="Revenue",
        y="Profit",
        size="Quantity",
        color="Category",
        hover_name="Product Name",
        color_discrete_sequence=[NAVY, BLUE_PRIMARY, BLUE_ACCENT, AMBER_WARN],
        hover_data={"MarginPct": ":.1f", "Quantity": ":,"},
    )
    fig.add_hline(y=0, line_dash="dash", line_color=CRIMSON_NEGATIVE)
    fig.update_xaxes(tickprefix="$")
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, "Product Profitability Matrix (Size = Quantity Sold)", height=430)


def build_quantity_sold_by_category_chart(df: pd.DataFrame) -> go.Figure:
    """Bar chart of total units sold by Subcategory."""
    sub_qty = (
        df.groupby(["Subcategory", "Category"], as_index=False)
        .agg(Quantity=("Quantity", "sum"))
        .sort_values("Quantity", ascending=True)
    )
    fig = go.Figure(
        go.Bar(
            x=sub_qty["Quantity"],
            y=sub_qty["Subcategory"],
            orientation="h",
            marker_color=BLUE_ACCENT,
            customdata=sub_qty["Category"],
            hovertemplate="<b>%{y}</b> (%{customdata})<br>Units Sold: %{x:,}<extra></extra>",
        )
    )
    return _apply_bi_layout(fig, "Quantity Sold by Subcategory", height=420)


# ---------------------------------------------------------------------------
# Page 4: Customer Analysis
# ---------------------------------------------------------------------------
def compute_customer_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-customer lifetime spend, order count, and segment tier."""
    cust = (
        df.groupby(["Customer ID", "Customer Name"], as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Units=("Quantity", "sum"),
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            FirstOrder=("Order Date", "min"),
            LastOrder=("Order Date", "max"),
        )
    )
    cust["AvgOrderValue"] = np.where(cust["Orders"] > 0, cust["Revenue"] / cust["Orders"], 0.0)
    cust["SpendSegment"] = np.select(
        [cust["Revenue"] >= 6000, cust["Revenue"] >= 2000],
        ["VIP ($6,000+)", "Mid-Tier ($2,000–$5,999)"],
        default="Standard (<$2,000)",
    )
    cust["BuyerType"] = np.where(cust["Orders"] > 1, "Repeat Customer", "One-Time Customer")
    return cust.sort_values("Revenue", ascending=False).reset_index(drop=True)


def build_customer_segmentation_chart(cust_df: pd.DataFrame) -> go.Figure:
    """Plot Customer Segmentation by Revenue and Headcount."""
    seg = (
        cust_df.groupby("SpendSegment", as_index=False)
        .agg(Customers=("Customer ID", "count"), Revenue=("Revenue", "sum"))
        .sort_values("Revenue", ascending=False)
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=seg["SpendSegment"],
            y=seg["Revenue"],
            name="Total Revenue ($)",
            marker_color=NAVY,
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=seg["SpendSegment"],
            y=seg["Customers"],
            name="Customer Count",
            mode="lines+markers+text",
            text=seg["Customers"],
            textposition="top center",
            line=dict(color=BLUE_ACCENT, width=2.5),
            hovertemplate="<b>%{x}</b><br>Customers: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Revenue ($)", tickprefix="$", secondary_y=False)
    fig.update_yaxes(title_text="Customers", showgrid=False, secondary_y=True)
    return _apply_bi_layout(fig, "Customer Spend Segmentation")


def build_new_vs_returning_chart(filtered_df: pd.DataFrame, full_df: pd.DataFrame) -> go.Figure:
    """Classify monthly revenue from New vs Returning customers based on first-ever order."""
    first_orders = (
        full_df.groupby("Customer ID", as_index=False)["Order Date"]
        .min()
        .rename(columns={"Order Date": "FirstOrderDate"})
    )
    first_orders["FirstMonth"] = pd.to_datetime(first_orders["FirstOrderDate"]).dt.to_period("M")

    merged = filtered_df.merge(first_orders[["Customer ID", "FirstMonth"]], on="Customer ID", how="left")
    merged["OrderMonth"] = merged["Order Date"].dt.to_period("M")
    merged["CustomerCohort"] = np.where(
        merged["OrderMonth"] == merged["FirstMonth"], "New Customer", "Returning Customer"
    )

    monthly_cohort = (
        merged.assign(MonthStart=merged["OrderMonth"].dt.to_timestamp())
        .groupby(["MonthStart", "CustomerCohort"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Customers=("Customer ID", "nunique"))
        .sort_values("MonthStart")
    )

    fig = px.bar(
        monthly_cohort,
        x="MonthStart",
        y="Revenue",
        color="CustomerCohort",
        barmode="stack",
        color_discrete_map={"New Customer": BLUE_LIGHT, "Returning Customer": BLUE_PRIMARY},
        custom_data=["Customers"],
    )
    fig.update_traces(
        hovertemplate="<b>%{x|%b %Y}</b><br>Revenue: $%{y:,.2f}<br>Customers: %{customdata[0]:,}<extra></extra>"
    )
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, "New vs Returning Customer Revenue by Month")


def build_top_customers_chart(cust_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Horizontal bar chart of top customers by revenue."""
    top = cust_df.head(top_n).iloc[::-1]
    fig = go.Figure(
        go.Bar(
            x=top["Revenue"],
            y=top["Customer Name"],
            orientation="h",
            marker_color=BLUE_PRIMARY,
            customdata=np.stack([top["Orders"], top["Profit"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b><br>Revenue: $%{x:,.2f}<br>"
                "Orders: %{customdata[0]}<br>Profit: $%{customdata[1]:,.2f}<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(tickprefix="$")
    return _apply_bi_layout(fig, f"Top {top_n} Customers by Revenue", height=400)


def build_purchase_patterns_chart(cust_df: pd.DataFrame) -> go.Figure:
    """Show distribution of customer order counts (purchase frequency)."""
    freq = (
        cust_df.assign(
            OrderBucket=np.select(
                [
                    cust_df["Orders"] == 1,
                    cust_df["Orders"].between(2, 3),
                    cust_df["Orders"].between(4, 6),
                ],
                ["1 Order", "2–3 Orders", "4–6 Orders"],
                default="7+ Orders",
            )
        )
        .groupby("OrderBucket", as_index=False)
        .agg(Customers=("Customer ID", "count"), AvgSpend=("Revenue", "mean"))
    )
    bucket_order = ["1 Order", "2–3 Orders", "4–6 Orders", "7+ Orders"]
    freq["OrderBucket"] = pd.Categorical(freq["OrderBucket"], categories=bucket_order, ordered=True)
    freq = freq.sort_values("OrderBucket")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=freq["OrderBucket"],
            y=freq["Customers"],
            name="Customers",
            marker_color=BLUE_ACCENT,
            hovertemplate="<b>%{x}</b><br>Customers: %{y:,}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=freq["OrderBucket"],
            y=freq["AvgSpend"],
            name="Avg Lifetime Spend ($)",
            mode="lines+markers",
            line=dict(color=NAVY, width=2.5),
            hovertemplate="<b>%{x}</b><br>Avg Spend: $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Customer Count", secondary_y=False)
    fig.update_yaxes(title_text="Avg Lifetime Spend ($)", tickprefix="$", showgrid=False, secondary_y=True)
    return _apply_bi_layout(fig, "Customer Purchase Frequency & Lifetime Spend")


# ---------------------------------------------------------------------------
# Page 5: Regional Analysis
# ---------------------------------------------------------------------------
def build_state_sales_map(df: pd.DataFrame) -> go.Figure:
    """Create US choropleth map of State-wise Sales."""
    state_df = (
        df.groupby(["State", "Region"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
    )
    state_df["StateCode"] = state_df["State"].map(US_STATE_CODES)
    state_df = state_df.dropna(subset=["StateCode"])

    fig = px.choropleth(
        state_df,
        locations="StateCode",
        locationmode="USA-states",
        color="Revenue",
        scope="usa",
        hover_name="State",
        color_continuous_scale=[[0.0, "#DBEAFE"], [0.5, BLUE_ACCENT], [1.0, NAVY]],
        custom_data=["Region", "Profit", "Orders"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b> (%{customdata[0]})<br>"
            "Revenue: $%{z:,.2f}<br>Profit: $%{customdata[1]:,.2f}<br>"
            "Orders: %{customdata[2]:,}<extra></extra>"
        )
    )
    fig.update_layout(
        geo=dict(bgcolor="#FFFFFF", lakecolor="#F8FAFC", showlakes=True),
        coloraxis_colorbar=dict(title="Sales ($)", tickprefix="$"),
    )
    return _apply_bi_layout(fig, "US State-Wise Sales Geographic Performance", height=440)


def build_region_profit_chart(df: pd.DataFrame) -> go.Figure:
    """Compare Region-wise Revenue, Profit, and Profit Margin."""
    reg = (
        df.groupby("Region", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Revenue", ascending=False)
    )
    reg["MarginPct"] = np.where(reg["Revenue"] > 0, reg["Profit"] / reg["Revenue"] * 100.0, 0.0)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=reg["Region"],
            y=reg["Revenue"],
            name="Revenue",
            marker_color=NAVY,
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=reg["Region"],
            y=reg["Profit"],
            name="Profit",
            marker_color=BLUE_ACCENT,
            customdata=reg["MarginPct"],
            hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<br>Margin: %{customdata:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix="$")
    return _apply_bi_layout(fig, "Region-Wise Revenue & Profit")


def build_city_sales_chart(df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Horizontal bar chart of Top Cities by Sales."""
    city = (
        df.groupby(["City", "State", "Region"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Revenue", ascending=False)
        .head(top_n)
        .iloc[::-1]
    )
    city["CityLabel"] = city["City"] + ", " + city["State"].map(US_STATE_CODES).fillna(city["State"])

    fig = go.Figure(
        go.Bar(
            x=city["Revenue"],
            y=city["CityLabel"],
            orientation="h",
            marker_color=BLUE_PRIMARY,
            customdata=np.stack([city["Region"], city["Profit"], city["Orders"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b> (%{customdata[0]})<br>Sales: $%{x:,.2f}<br>"
                "Profit: $%{customdata[1]:,.2f}<br>Orders: %{customdata[2]:,}<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(tickprefix="$")
    return _apply_bi_layout(fig, f"Top {top_n} Cities by Sales", height=440)


# ---------------------------------------------------------------------------
# Page 6: Automated Business Insights
# ---------------------------------------------------------------------------
def generate_business_insights(df: pd.DataFrame) -> dict[str, object]:
    """Compute structured diagnostic insights and actionable recommendations."""
    if df.empty:
        return {
            "declining_products": pd.DataFrame(),
            "high_profit_products": pd.DataFrame(),
            "loss_making_categories": pd.DataFrame(),
            "loss_making_subcategories": pd.DataFrame(),
            "at_risk_customers": pd.DataFrame(),
            "retention_summary": {},
            "recommendations": [],
        }

    work = df.copy()
    work["Order Date"] = pd.to_datetime(work["Order Date"])
    max_date = work["Order Date"].max()
    min_date = work["Order Date"].min()
    midpoint = min_date + (max_date - min_date) / 2

    # 1. Declining sales detection (compare second half vs first half of active window)
    first_half = work[work["Order Date"] <= midpoint].groupby("Product Name")["Sales"].sum()
    second_half = work[work["Order Date"] > midpoint].groupby("Product Name")["Sales"].sum()
    trend_df = pd.DataFrame({"EarlySales": first_half, "RecentSales": second_half}).fillna(0.0)
    trend_df["ChangeDollar"] = trend_df["RecentSales"] - trend_df["EarlySales"]
    trend_df["ChangePct"] = np.where(
        trend_df["EarlySales"] > 0,
        trend_df["ChangeDollar"] / trend_df["EarlySales"] * 100.0,
        0.0,
    )
    declining_products = (
        trend_df[trend_df["ChangeDollar"] < 0]
        .sort_values("ChangeDollar", ascending=True)
        .reset_index()
        .head(8)
    )

    # 2. High-profit products
    prod_df = compute_product_summary(work)
    high_profit_products = prod_df.sort_values("Profit", ascending=False).head(8)

    # 3. Loss-making categories & subcategories
    cat_agg = (
        work.groupby("Category", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), AvgDiscount=("Discount", "mean"))
    )
    cat_agg["MarginPct"] = np.where(cat_agg["Revenue"] > 0, cat_agg["Profit"] / cat_agg["Revenue"] * 100.0, 0.0)
    loss_making_categories = cat_agg[cat_agg["Profit"] < 0].sort_values("Profit")

    sub_agg = (
        work.groupby(["Category", "Subcategory"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), AvgDiscount=("Discount", "mean"))
    )
    sub_agg["MarginPct"] = np.where(sub_agg["Revenue"] > 0, sub_agg["Profit"] / sub_agg["Revenue"] * 100.0, 0.0)
    loss_making_subcategories = sub_agg[sub_agg["Profit"] < 0].sort_values("Profit")

    # 4. Customer retention opportunities
    cust_df = compute_customer_summary(work)
    total_cust = len(cust_df)
    repeat_cust = int((cust_df["Orders"] > 1).sum())
    one_time_cust = total_cust - repeat_cust
    repeat_rate = (repeat_cust / total_cust * 100.0) if total_cust > 0 else 0.0

    inactivity_cutoff = max_date - pd.Timedelta(days=120)
    at_risk_customers = (
        cust_df[(cust_df["Revenue"] >= 2000) & (cust_df["LastOrder"] < inactivity_cutoff)]
        .sort_values("Revenue", ascending=False)
        .head(10)
    )

    retention_summary = {
        "total_customers": total_cust,
        "repeat_customers": repeat_cust,
        "one_time_customers": one_time_cust,
        "repeat_rate_pct": round(repeat_rate, 1),
        "at_risk_high_value_count": int(
            len(cust_df[(cust_df["Revenue"] >= 2000) & (cust_df["LastOrder"] < inactivity_cutoff)])
        ),
        "at_risk_revenue_exposure": round(
            float(
                cust_df[(cust_df["Revenue"] >= 2000) & (cust_df["LastOrder"] < inactivity_cutoff)][
                    "Revenue"
                ].sum()
            ),
            2,
        ),
    }

    # 5. Actionable recommendations grounded in filtered numbers
    recommendations: list[dict[str, str]] = []
    if not loss_making_categories.empty:
        top_loss_cat = loss_making_categories.iloc[0]
        recommendations.append(
            {
                "priority": "High",
                "area": "Pricing & Discount Governance",
                "finding": (
                    f"{top_loss_cat['Category']} generated ${top_loss_cat['Profit']:,.2f} net profit "
                    f"({top_loss_cat['MarginPct']:.1f}% margin) at an average discount of "
                    f"{top_loss_cat['AvgDiscount']*100:.1f}%."
                ),
                "action": (
                    "Cap promotional discounts at 15% on heavy freight items and renegotiate "
                    "supplier/shipping rates for loss-making subcategories."
                ),
            }
        )

    if not declining_products.empty:
        worst_decline = declining_products.iloc[0]
        recommendations.append(
            {
                "priority": "High",
                "area": "Product Lifecycle & Demand Recovery",
                "finding": (
                    f"'{worst_decline['Product Name']}' declined by "
                    f"${abs(worst_decline['ChangeDollar']):,.2f} ({worst_decline['ChangePct']:.1f}%) "
                    "in the second half of the selected period."
                ),
                "action": (
                    "Audit demand drivers for declining office/legacy SKUs, bundle slow movers "
                    "with growing Technology items, or trim inventory carry."
                ),
            }
        )

    if not high_profit_products.empty:
        star = high_profit_products.iloc[0]
        recommendations.append(
            {
                "priority": "Medium",
                "area": "High-Margin Growth Expansion",
                "finding": (
                    f"'{star['Product Name']}' ({star['Category']}) delivered "
                    f"${star['Profit']:,.2f} profit at a {star['MarginPct']:.1f}% margin."
                ),
                "action": (
                    "Feature top-margin Technology and Accessories SKUs in cross-sell campaigns "
                    "and allocate sales incentives toward profit rather than gross volume."
                ),
            }
        )

    recommendations.append(
        {
            "priority": "Medium",
            "area": "Customer Retention & Win-Back",
            "finding": (
                f"{one_time_cust:,} customers ({100 - repeat_rate:.1f}%) placed only one order, "
                f"and {retention_summary['at_risk_high_value_count']} high-value accounts "
                f"(${retention_summary['at_risk_revenue_exposure']:,.2f} historical spend) have been "
                "inactive for 120+ days."
            ),
            "action": (
                "Launch a targeted 90-day post-purchase onboarding sequence for one-time buyers "
                "and dedicated account outreach for lapsed VIP/Mid-Tier accounts."
            ),
        }
    )

    return {
        "declining_products": declining_products,
        "high_profit_products": high_profit_products,
        "loss_making_categories": loss_making_categories,
        "loss_making_subcategories": loss_making_subcategories,
        "at_risk_customers": at_risk_customers,
        "retention_summary": retention_summary,
        "recommendations": recommendations,
    }


def export_sample_charts(df: pd.DataFrame, output_dir: Path | None = None) -> list[Path]:
    """Export interactive Plotly HTML snapshots to charts/ for portfolio inspection."""
    target_dir = output_dir or CHARTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    prod_df = compute_product_summary(df)
    cust_df = compute_customer_summary(df)

    charts = {
        "01_monthly_revenue_trend.html": build_monthly_revenue_trend(df),
        "02_revenue_vs_profit.html": build_revenue_vs_profit_chart(df),
        "03_category_performance.html": build_category_performance_chart(df),
        "04_subcategory_profitability.html": build_subcategory_performance_chart(df),
        "05_customer_segmentation.html": build_customer_segmentation_chart(cust_df),
        "06_us_state_sales_map.html": build_state_sales_map(df),
        "07_top_10_products_profit.html": build_top_bottom_products_chart(prod_df, metric="Profit"),
    }

    saved_paths: list[Path] = []
    for filename, fig in charts.items():
        path = target_dir / filename
        fig.write_html(path, include_plotlyjs="cdn")
        saved_paths.append(path)
    return saved_paths

