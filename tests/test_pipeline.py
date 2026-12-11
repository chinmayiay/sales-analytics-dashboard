"""Automated quality checks for data generation, cleaning, SQLite, analytics, and charts."""

from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analysis import (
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
from data_cleaning import REQUIRED_COLUMNS, clean_sales_data
from data_generator import generate_sales_dataset
from database import build_sqlite_database, parse_sql_queries, run_all_sample_queries


def test_data_generation_and_cleaning(tmp_path: Path) -> None:
    raw_df = generate_sales_dataset(num_records=5500, seed=42, inject_dirty_records=True)
    assert len(raw_df) >= 5500
    assert all(col in raw_df.columns for col in REQUIRED_COLUMNS)
    assert raw_df.isna().sum().sum() > 0  # Dirty nulls injected as expected

    cleaned_df, report = clean_sales_data(raw_df)
    assert len(cleaned_df) >= 5000
    assert report.duplicates_removed > 0
    assert report.missing_values_after == 0
    assert report.formula_check_passed is True
    assert report.dtype_check_passed is True
    assert cleaned_df.duplicated(subset=["Order ID", "Product Name"]).sum() == 0


def test_sqlite_and_all_16_sql_queries(tmp_path: Path) -> None:
    raw_df = generate_sales_dataset(num_records=5200, seed=7, inject_dirty_records=True)
    cleaned_df, _ = clean_sales_data(raw_df)

    db_path = tmp_path / "test_sales.db"
    build_sqlite_database(cleaned_df, db_path=db_path)

    queries = parse_sql_queries()
    assert len(queries) >= 15

    results = run_all_sample_queries(db_path=db_path)
    assert len(results) == len(queries)
    for name, df_res in results.items():
        assert not df_res.empty, f"Query returned empty result: {name}"


def test_kpis_filters_and_csv_export(tmp_path: Path) -> None:
    raw_df = generate_sales_dataset(num_records=5200, seed=42, inject_dirty_records=False)
    cleaned_df, _ = clean_sales_data(raw_df)

    kpis = compute_executive_kpis(cleaned_df)
    expected_aov = round(kpis["total_revenue"] / kpis["total_orders"], 2)
    expected_margin = round(kpis["total_profit"] / kpis["total_revenue"] * 100.0, 2)
    assert kpis["avg_order_value"] == expected_aov
    assert kpis["profit_margin_pct"] == expected_margin

    # Filter by region + category + search
    filtered = apply_filters(
        cleaned_df,
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
        regions=["West"],
        categories=["Technology"],
        search_query="Monitor",
    )
    assert not filtered.empty
    assert set(filtered["Region"].unique()) == {"West"}
    assert set(filtered["Category"].unique()) == {"Technology"}
    assert filtered["Order Date"].min() >= pd.Timestamp("2025-01-01")
    assert filtered["Order Date"].max() <= pd.Timestamp("2025-12-31")
    assert filtered["Product Name"].str.contains("Monitor", case=False).all()

    # CSV round-trip
    export_file = tmp_path / "filtered.csv"
    filtered.to_csv(export_file, index=False)
    reloaded = pd.read_csv(export_file)
    assert len(reloaded) == len(filtered)


def test_all_charts_and_business_insights() -> None:
    raw_df = generate_sales_dataset(num_records=5200, seed=42, inject_dirty_records=True)
    cleaned_df, _ = clean_sales_data(raw_df)

    prod_df = compute_product_summary(cleaned_df)
    cust_df = compute_customer_summary(cleaned_df)
    period_m = compute_period_sales(cleaned_df, "Monthly")

    figures = [
        build_monthly_revenue_trend(cleaned_df),
        build_revenue_vs_profit_chart(cleaned_df),
        build_sales_period_chart(period_m, "Monthly"),
        build_sales_growth_chart(period_m, "Monthly"),
        build_weekday_performance_chart(cleaned_df),
        build_top_bottom_products_chart(prod_df, metric="Revenue", bottom=False),
        build_top_bottom_products_chart(prod_df, metric="Profit", bottom=True),
        build_category_performance_chart(cleaned_df),
        build_subcategory_performance_chart(cleaned_df),
        build_quantity_sold_by_category_chart(cleaned_df),
        build_quantity_and_profitability_scatter(prod_df),
        build_customer_segmentation_chart(cust_df),
        build_new_vs_returning_chart(cleaned_df, cleaned_df),
        build_top_customers_chart(cust_df),
        build_purchase_patterns_chart(cust_df),
        build_state_sales_map(cleaned_df),
        build_region_profit_chart(cleaned_df),
        build_city_sales_chart(cleaned_df),
    ]
    for fig in figures:
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    insights = generate_business_insights(cleaned_df)
    assert not insights["declining_products"].empty
    assert not insights["high_profit_products"].empty
    assert not insights["loss_making_categories"].empty
    assert not insights["loss_making_subcategories"].empty
    assert len(insights["recommendations"]) >= 3


def test_streamlit_app_all_pages_and_filters() -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    pages = [
        "Executive Overview",
        "Sales Analysis",
        "Product Analysis",
        "Customer Analysis",
        "Regional Analysis",
        "Business Insights",
    ]
    for page in pages:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"Exception rendering page {page}: {at.exception}"

    # Verify interactive filters & search update cleanly
    at.sidebar.radio[0].set_value("Executive Overview").run()
    at.sidebar.multiselect[0].select("West").run()
    at.sidebar.multiselect[1].select("Technology").run()
    at.sidebar.text_input[0].set_value("Monitor").run()
    assert not at.exception

    # Verify empty-result warning handles unmatched searches gracefully
    at.sidebar.text_input[0].set_value("ZZZ_NO_MATCH").run()
    assert not at.exception
    assert len(at.warning) > 0


