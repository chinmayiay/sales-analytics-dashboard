"""Sales Performance & Business Intelligence Dashboard (Streamlit Application).

Interactive 6-page BI application powered by Pandas, NumPy, SQLite, and Plotly.
NOTE: Uses 100% synthetic sample sales data for portfolio demonstration.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

from analysis import (
    NAVY,
    BLUE_PRIMARY,
    apply_filters,
    build_category_performance_chart,
    build_city_sales_chart,
    build_customer_segmentation_chart,
    build_monthly_revenue_trend,
    build_new_vs_returning_chart,
    build_purchase_patterns_chart,
    build_quantity_and_profitability_scatter,
    build_quantity_sold_by_category_chart,
    build_region_profit_chart,
    build_revenue_vs_profit_chart,
    build_sales_growth_chart,
    build_sales_period_chart,
    build_state_sales_map,
    build_subcategory_performance_chart,
    build_top_bottom_products_chart,
    build_top_customers_chart,
    build_weekday_performance_chart,
    compute_customer_summary,
    compute_executive_kpis,
    compute_period_sales,
    compute_product_summary,
    generate_business_insights,
)
from data_cleaning import run_cleaning_pipeline
from data_generator import SYNTHETIC_NOTICE, generate_sales_dataset, save_raw_dataset
from database import build_sqlite_database, execute_sql_query, parse_sql_queries

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
CLEANED_CSV = DATA_DIR / "cleaned_sales_data.csv"
DB_PATH = DATA_DIR / "sales_bi.db"

PAGES = [
    "Executive Overview",
    "Sales Analysis",
    "Product Analysis",
    "Customer Analysis",
    "Regional Analysis",
    "Business Insights",
]

st.set_page_config(
    page_title="Sales Performance & BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Apply clean white & navy corporate BI styling."""
    st.markdown(
        f"""
        <style>
            .stApp {{
                background-color: #FFFFFF;
                color: #111827;
            }}
            section[data-testid="stSidebar"] {{
                background-color: #F4F7FB;
                border-right: 1px solid #E2E8F0;
            }}
            .bi-header-bar {{
                background: linear-gradient(90deg, {NAVY} 0%, {BLUE_PRIMARY} 100%);
                color: #FFFFFF;
                padding: 1.15rem 1.5rem;
                border-radius: 10px;
                margin-bottom: 1.1rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 0.75rem;
            }}
            .bi-header-title {{
                font-size: 1.45rem;
                font-weight: 700;
                margin: 0;
                letter-spacing: -0.01em;
            }}
            .bi-header-sub {{
                font-size: 0.86rem;
                color: #DBEAFE;
                margin: 0.2rem 0 0 0;
            }}
            .synthetic-badge {{
                background-color: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.35);
                color: #FFFFFF;
                padding: 0.32rem 0.75rem;
                border-radius: 999px;
                font-size: 0.76rem;
                font-weight: 600;
                letter-spacing: 0.03em;
            }}
            .kpi-card {{
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-top: 4px solid {BLUE_PRIMARY};
                border-radius: 8px;
                padding: 0.9rem 1rem;
                box-shadow: 0 1px 3px rgba(15, 39, 68, 0.06);
                margin-bottom: 0.6rem;
            }}
            .kpi-card.negative {{
                border-top-color: #DC2626;
            }}
            .kpi-label {{
                font-size: 0.78rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                color: #64748B;
                margin-bottom: 0.3rem;
            }}
            .kpi-value {{
                font-size: 1.55rem;
                font-weight: 700;
                color: {NAVY};
                line-height: 1.2;
            }}
            .kpi-sub {{
                font-size: 0.78rem;
                color: #475569;
                margin-top: 0.28rem;
            }}
            .insight-card {{
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-left: 4px solid {NAVY};
                border-radius: 8px;
                padding: 0.95rem 1.1rem;
                margin-bottom: 0.75rem;
            }}
            .insight-card.high {{
                border-left-color: #DC2626;
                background-color: #FEF2F2;
            }}
            .insight-card.medium {{
                border-left-color: {BLUE_PRIMARY};
                background-color: #EFF6FF;
            }}
            .section-title {{
                color: {NAVY};
                font-size: 1.12rem;
                font-weight: 700;
                margin: 0.75rem 0 0.4rem 0;
                padding-bottom: 0.25rem;
                border-bottom: 2px solid #E2E8F0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtitle: str = "", negative: bool = False) -> None:
    """Render a styled corporate KPI card."""
    neg_cls = " negative" if negative else ""
    st.markdown(
        f"""
        <div class="kpi-card{neg_cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Loading sales data...")
def load_sales_data() -> pd.DataFrame:
    """Load cleaned sales CSV, bootstrapping generation/cleaning/SQLite if missing."""
    if not CLEANED_CSV.exists():
        raw_df = generate_sales_dataset(num_records=6000, seed=42, inject_dirty_records=True)
        save_raw_dataset(raw_df)
        cleaned_df, _ = run_cleaning_pipeline()
        build_sqlite_database(cleaned_df, db_path=DB_PATH)
    else:
        cleaned_df = pd.read_csv(CLEANED_CSV)
        cleaned_df["Order Date"] = pd.to_datetime(cleaned_df["Order Date"])
        if not DB_PATH.exists():
            build_sqlite_database(cleaned_df, db_path=DB_PATH)

    cleaned_df["Order Date"] = pd.to_datetime(cleaned_df["Order Date"])
    return cleaned_df


def render_sidebar_and_filters(full_df: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    """Render navigation, global filters, and filtered CSV download in sidebar."""
    with st.sidebar:
        st.markdown(f"### <span style='color:{NAVY}'>Sales BI Navigation</span>", unsafe_allow_html=True)
        selected_page = st.radio("Dashboard Page", PAGES, label_visibility="collapsed")

        st.divider()
        st.markdown(f"#### <span style='color:{NAVY}'>Global Filters</span>", unsafe_allow_html=True)

        min_date = full_df["Order Date"].min().date()
        max_date = full_df["Order Date"].max().date()
        date_selection = st.date_input(
            "Order Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        if isinstance(date_selection, tuple) and len(date_selection) == 2:
            start_date, end_date = date_selection
        else:
            start_date, end_date = min_date, max_date

        all_regions = sorted(full_df["Region"].unique().tolist())
        selected_regions = st.multiselect("Region", options=all_regions, default=[])

        all_categories = sorted(full_df["Category"].unique().tolist())
        selected_categories = st.multiselect("Category", options=all_categories, default=[])

        scoped_df = (
            full_df[full_df["Category"].isin(selected_categories)]
            if selected_categories
            else full_df
        )
        all_products = sorted(scoped_df["Product Name"].unique().tolist())
        selected_products = st.multiselect("Product", options=all_products, default=[])

        search_query = st.text_input(
            "Search (Order, Customer, Product, City)",
            placeholder="e.g., Laptop, Seattle, ORD-2026...",
        )

        filtered_df = apply_filters(
            full_df,
            start_date=pd.Timestamp(start_date),
            end_date=pd.Timestamp(end_date),
            regions=selected_regions,
            categories=selected_categories,
            products=selected_products,
            search_query=search_query,
        )

        st.caption(f"Showing **{len(filtered_df):,}** of **{len(full_df):,}** order line items")

        csv_bytes = filtered_df.assign(
            **{"Order Date": filtered_df["Order Date"].dt.strftime("%Y-%m-%d")}
        ).to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Data (CSV)",
            data=csv_bytes,
            file_name="filtered_sales_data.csv",
            mime="text/csv",
            width="stretch",
        )

        st.divider()
        st.caption(SYNTHETIC_NOTICE)

    return selected_page, filtered_df


def render_page_header(page_title: str, subtitle: str) -> None:
    """Render top corporate header bar with synthetic data badge."""
    st.markdown(
        f"""
        <div class="bi-header-bar">
            <div>
                <div class="bi-header-title">Sales Performance & BI Dashboard — {page_title}</div>
                <div class="bi-header-sub">{subtitle}</div>
            </div>
            <div class="synthetic-badge">SYNTHETIC SAMPLE DATA</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_executive_overview(df: pd.DataFrame) -> None:
    """Page 1: Executive KPIs, Monthly Revenue Trend, and Revenue vs Profit."""
    render_page_header(
        "Executive Overview",
        "High-level revenue, profitability, order volume, and customer performance snapshot.",
    )
    kpis = compute_executive_kpis(df)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        render_kpi_card("Total Revenue", f"${kpis['total_revenue']:,.0f}", f"{kpis['total_units']:,} units sold")
    with c2:
        render_kpi_card(
            "Total Profit",
            f"${kpis['total_profit']:,.0f}",
            f"Cost: ${kpis['total_cost']:,.0f}",
            negative=kpis["total_profit"] < 0,
        )
    with c3:
        render_kpi_card("Total Orders", f"{kpis['total_orders']:,}", f"{len(df):,} line items")
    with c4:
        render_kpi_card("Total Customers", f"{kpis['total_customers']:,}", "Active buyers")
    with c5:
        render_kpi_card("Avg Order Value", f"${kpis['avg_order_value']:,.2f}", "Revenue per order")
    with c6:
        render_kpi_card(
            "Profit Margin",
            f"{kpis['profit_margin_pct']:.1f}%",
            "Net profit / revenue",
            negative=kpis["profit_margin_pct"] < 0,
        )

    col_left, col_right = st.columns(2)
    with col_left:
        st.plotly_chart(build_monthly_revenue_trend(df), width="stretch")
    with col_right:
        st.plotly_chart(build_revenue_vs_profit_chart(df), width="stretch")

    st.markdown('<div class="section-title">Filtered Transactions Preview</div>', unsafe_allow_html=True)
    preview = df.sort_values("Order Date", ascending=False).head(100).copy()
    preview["Order Date"] = preview["Order Date"].dt.strftime("%Y-%m-%d")
    st.dataframe(preview, width="stretch", hide_index=True)


def page_sales_analysis(df: pd.DataFrame) -> None:
    """Page 2: Daily, Monthly, Quarterly, Yearly sales, Weekday & Growth %."""
    render_page_header(
        "Sales Analysis",
        "Multi-granularity revenue trends, period-over-period growth rates, and weekday demand patterns.",
    )

    granularity = st.radio(
        "Select Time Granularity",
        options=["Daily", "Monthly", "Quarterly", "Yearly"],
        index=1,
        horizontal=True,
    )
    period_df = compute_period_sales(df, granularity=granularity)

    latest_rev = float(period_df["Revenue"].iloc[-1]) if not period_df.empty else 0.0
    latest_growth = period_df["GrowthPct"].dropna().iloc[-1] if not period_df["GrowthPct"].dropna().empty else 0.0
    avg_period_rev = float(period_df["Revenue"].mean()) if not period_df.empty else 0.0
    best_row = period_df.loc[period_df["Revenue"].idxmax()] if not period_df.empty else None

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(f"Latest {granularity} Sales", f"${latest_rev:,.0f}", str(period_df["PeriodLabel"].iloc[-1]) if not period_df.empty else "-")
    with k2:
        render_kpi_card(
            "Latest Growth %",
            f"{latest_growth:+.1f}%",
            "Period-over-period change",
            negative=latest_growth < 0,
        )
    with k3:
        render_kpi_card(f"Avg {granularity} Sales", f"${avg_period_rev:,.0f}", f"Across {len(period_df):,} periods")
    with k4:
        best_label = str(best_row["PeriodLabel"]) if best_row is not None else "-"
        best_val = float(best_row["Revenue"]) if best_row is not None else 0.0
        render_kpi_card(f"Peak {granularity} Sales", f"${best_val:,.0f}", f"Period: {best_label}")

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(build_sales_period_chart(period_df, granularity), width="stretch")
    with c2:
        st.plotly_chart(build_sales_growth_chart(period_df, granularity), width="stretch")

    st.plotly_chart(build_weekday_performance_chart(df), width="stretch")

    with st.expander(f"View {granularity} Sales & Growth Table"):
        display_df = period_df[["PeriodLabel", "Orders", "Units", "Revenue", "Profit", "GrowthPct"]].rename(
            columns={"PeriodLabel": "Period", "GrowthPct": "Sales Growth (%)"}
        )
        st.dataframe(display_df, width="stretch", hide_index=True)


def page_product_analysis(df: pd.DataFrame) -> None:
    """Page 3: Top/Bottom 10 products, Category/Subcategory, Quantity, Profitability."""
    render_page_header(
        "Product Analysis",
        "Product portfolio ranking, category margins, unit volumes, and profitability matrix.",
    )
    prod_df = compute_product_summary(df)

    rank_metric = st.radio(
        "Rank Top 10 & Bottom 10 Products By",
        options=["Revenue", "Profit"],
        horizontal=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            build_top_bottom_products_chart(prod_df, metric=rank_metric, top_n=10, bottom=False),
            width="stretch",
        )
    with col2:
        st.plotly_chart(
            build_top_bottom_products_chart(prod_df, metric=rank_metric, top_n=10, bottom=True),
            width="stretch",
        )

    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(build_category_performance_chart(df), width="stretch")
    with col4:
        st.plotly_chart(build_subcategory_performance_chart(df), width="stretch")

    col5, col6 = st.columns(2)
    with col5:
        st.plotly_chart(build_quantity_sold_by_category_chart(df), width="stretch")
    with col6:
        st.plotly_chart(build_quantity_and_profitability_scatter(prod_df), width="stretch")

    st.markdown('<div class="section-title">Product Profitability Table</div>', unsafe_allow_html=True)
    st.dataframe(
        prod_df.style.format(
            {
                "Revenue": "${:,.2f}",
                "Cost": "${:,.2f}",
                "Profit": "${:,.2f}",
                "AvgDiscount": "{:.1%}",
                "MarginPct": "{:.1f}%",
            }
        ),
        width="stretch",
        hide_index=True,
    )


def page_customer_analysis(df: pd.DataFrame, full_df: pd.DataFrame) -> None:
    """Page 4: Customer segmentation, Repeat vs New/Returning, Top customers, Patterns."""
    render_page_header(
        "Customer Analysis",
        "Spend segmentation, retention cohorts, top revenue accounts, and purchase frequency patterns.",
    )
    cust_df = compute_customer_summary(df)
    total_cust = len(cust_df)
    repeat_cust = int((cust_df["Orders"] > 1).sum())
    repeat_rate = (repeat_cust / total_cust * 100.0) if total_cust > 0 else 0.0
    avg_ltv = float(cust_df["Revenue"].mean()) if total_cust > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Unique Customers", f"{total_cust:,}", "In filtered selection")
    with k2:
        render_kpi_card("Repeat Customers", f"{repeat_cust:,}", "2+ orders placed")
    with k3:
        render_kpi_card("Repeat Purchase Rate", f"{repeat_rate:.1f}%", f"{total_cust - repeat_cust:,} one-time buyers")
    with k4:
        render_kpi_card("Avg Customer Spend", f"${avg_ltv:,.2f}", "Average revenue per customer")

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(build_customer_segmentation_chart(cust_df), width="stretch")
    with c2:
        st.plotly_chart(build_new_vs_returning_chart(df, full_df), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(build_top_customers_chart(cust_df, top_n=10), width="stretch")
    with c4:
        st.plotly_chart(build_purchase_patterns_chart(cust_df), width="stretch")

    st.markdown('<div class="section-title">Top 25 Customers Summary</div>', unsafe_allow_html=True)
    top_table = cust_df.head(25).copy()
    top_table["FirstOrder"] = pd.to_datetime(top_table["FirstOrder"]).dt.strftime("%Y-%m-%d")
    top_table["LastOrder"] = pd.to_datetime(top_table["LastOrder"]).dt.strftime("%Y-%m-%d")
    st.dataframe(
        top_table.style.format(
            {"Revenue": "${:,.2f}", "Profit": "${:,.2f}", "AvgOrderValue": "${:,.2f}"}
        ),
        width="stretch",
        hide_index=True,
    )


def page_regional_analysis(df: pd.DataFrame) -> None:
    """Page 5: State-wise sales, City-wise sales, Region-wise profit, Geographic performance."""
    render_page_header(
        "Regional Analysis",
        "Geographic revenue distribution across US regions, states, and metropolitan cities.",
    )

    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        st.plotly_chart(build_state_sales_map(df), width="stretch")
    with c2:
        st.plotly_chart(build_region_profit_chart(df), width="stretch")

    st.plotly_chart(build_city_sales_chart(df, top_n=15), width="stretch")

    st.markdown('<div class="section-title">State & City Geographic Performance</div>', unsafe_allow_html=True)
    geo_table = (
        df.groupby(["Region", "State", "City"], as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Customers=("Customer ID", "nunique"),
            Units=("Quantity", "sum"),
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
        .sort_values("Revenue", ascending=False)
    )
    geo_table["MarginPct"] = (geo_table["Profit"] / geo_table["Revenue"] * 100.0).round(1)
    st.dataframe(
        geo_table.style.format(
            {"Revenue": "${:,.2f}", "Profit": "${:,.2f}", "MarginPct": "{:.1f}%"}
        ),
        width="stretch",
        hide_index=True,
    )


def page_business_insights(df: pd.DataFrame) -> None:
    """Page 6: Automated diagnostic findings, recommendations & SQL explorer."""
    render_page_header(
        "Business Insights & Recommendations",
        "Automated diagnostics on declining sales, profit drivers, loss-making lines, and retention.",
    )
    insights = generate_business_insights(df)

    st.markdown('<div class="section-title">Actionable Business Recommendations</div>', unsafe_allow_html=True)
    for rec in insights["recommendations"]:
        cls = "high" if rec["priority"] == "High" else "medium"
        st.markdown(
            f"""
            <div class="insight-card {cls}">
                <strong>[{rec['priority']} Priority] {rec['area']}</strong><br/>
                <span><b>Finding:</b> {rec['finding']}</span><br/>
                <span><b>Recommendation:</b> {rec['action']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="section-title">Declining Sales Products</div>', unsafe_allow_html=True)
        dec = insights["declining_products"]
        if dec.empty:
            st.info("No declining products detected in the selected window.")
        else:
            st.dataframe(
                dec.style.format(
                    {
                        "EarlySales": "${:,.2f}",
                        "RecentSales": "${:,.2f}",
                        "ChangeDollar": "${:,.2f}",
                        "ChangePct": "{:+.1f}%",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    with c2:
        st.markdown('<div class="section-title">Top High-Profit Products</div>', unsafe_allow_html=True)
        high_p = insights["high_profit_products"][
            ["Product Name", "Category", "Revenue", "Profit", "MarginPct"]
        ]
        st.dataframe(
            high_p.style.format(
                {"Revenue": "${:,.2f}", "Profit": "${:,.2f}", "MarginPct": "{:.1f}%"}
            ),
            width="stretch",
            hide_index=True,
        )

    c3, c4 = st.columns(2)
    with c3:
        st.markdown('<div class="section-title">Loss-Making Categories & Subcategories</div>', unsafe_allow_html=True)
        loss_cat = insights["loss_making_categories"]
        loss_sub = insights["loss_making_subcategories"]
        if loss_cat.empty and loss_sub.empty:
            st.success("All categories and subcategories are profitable in this selection.")
        else:
            if not loss_cat.empty:
                st.write("**Loss-Making Categories:**")
                st.dataframe(
                    loss_cat.style.format(
                        {
                            "Revenue": "${:,.2f}",
                            "Profit": "${:,.2f}",
                            "AvgDiscount": "{:.1%}",
                            "MarginPct": "{:.1f}%",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )
            if not loss_sub.empty:
                st.write("**Loss-Making Subcategories:**")
                st.dataframe(
                    loss_sub.style.format(
                        {
                            "Revenue": "${:,.2f}",
                            "Profit": "${:,.2f}",
                            "AvgDiscount": "{:.1%}",
                            "MarginPct": "{:.1f}%",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )

    with c4:
        st.markdown('<div class="section-title">Customer Retention Opportunities</div>', unsafe_allow_html=True)
        ret = insights["retention_summary"]
        st.write(
            f"Repeat Rate: **{ret.get('repeat_rate_pct', 0)}%** | "
            f"One-Time Buyers: **{ret.get('one_time_customers', 0):,}** | "
            f"Lapsed High-Value Accounts (120+ days): **{ret.get('at_risk_high_value_count', 0)}** "
            f"(${ret.get('at_risk_revenue_exposure', 0):,.2f} historical spend)"
        )
        at_risk = insights["at_risk_customers"]
        if at_risk.empty:
            st.info("No lapsed high-value accounts found for this filter selection.")
        else:
            display_risk = at_risk[["Customer ID", "Customer Name", "Orders", "Revenue", "LastOrder"]].copy()
            display_risk["LastOrder"] = pd.to_datetime(display_risk["LastOrder"]).dt.strftime("%Y-%m-%d")
            st.dataframe(
                display_risk.style.format({"Revenue": "${:,.2f}"}),
                width="stretch",
                hide_index=True,
            )

    with st.expander("SQLite Analytical Query Explorer (16 Portfolio SQL Queries)"):
        queries = parse_sql_queries()
        query_options = {f"{q.query_id}: {q.title}": q for q in queries}
        selected_label = st.selectbox("Choose a SQL Query to Run Against sales_bi.db", list(query_options.keys()))
        chosen = query_options[selected_label]
        st.caption(f"**Purpose:** {chosen.purpose}")
        st.code(chosen.sql, language="sql")
        result_df = execute_sql_query(chosen.sql, db_path=DB_PATH)
        st.dataframe(result_df, width="stretch", hide_index=True)


def main() -> None:
    inject_custom_css()
    full_df = load_sales_data()
    selected_page, filtered_df = render_sidebar_and_filters(full_df)

    if filtered_df.empty:
        render_page_header(selected_page, "No matching records found for active filters.")
        st.warning("No orders match your current filter or search criteria. Adjust or clear filters in the sidebar.")
        return

    if selected_page == "Executive Overview":
        page_executive_overview(filtered_df)
    elif selected_page == "Sales Analysis":
        page_sales_analysis(filtered_df)
    elif selected_page == "Product Analysis":
        page_product_analysis(filtered_df)
    elif selected_page == "Customer Analysis":
        page_customer_analysis(filtered_df, full_df)
    elif selected_page == "Regional Analysis":
        page_regional_analysis(filtered_df)
    elif selected_page == "Business Insights":
        page_business_insights(filtered_df)


if __name__ == "__main__":
    main()

