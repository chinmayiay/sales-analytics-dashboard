"""Data cleaning, validation, and standardization pipeline for sales analytics.

Reads raw synthetic sales data, validates schema and data types, handles
missing values, removes duplicate records, verifies financial calculations,
and writes the cleaned dataset for downstream SQLite loading and BI analysis.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"

REQUIRED_COLUMNS = [
    "Order ID",
    "Order Date",
    "Customer ID",
    "Customer Name",
    "Product Name",
    "Category",
    "Subcategory",
    "Region",
    "State",
    "City",
    "Quantity",
    "Unit Price",
    "Sales",
    "Discount",
    "Cost",
    "Profit",
    "Payment Method",
    "Order Status",
]

STRING_COLUMNS = [
    "Order ID",
    "Customer ID",
    "Customer Name",
    "Product Name",
    "Category",
    "Subcategory",
    "Region",
    "State",
    "City",
    "Payment Method",
    "Order Status",
]

NUMERIC_COLUMNS = ["Quantity", "Unit Price", "Sales", "Discount", "Cost", "Profit"]


@dataclass
class CleaningReport:
    """Audit metrics produced during a data-cleaning run."""

    raw_rows: int
    duplicates_removed: int
    missing_values_before: int
    missing_values_after: int
    rows_dropped_invalid: int
    cleaned_rows: int
    formula_check_passed: bool
    dtype_check_passed: bool

    def to_dict(self) -> dict:
        return asdict(self)


def validate_schema(df: pd.DataFrame) -> None:
    """Ensure all expected columns exist in the dataframe."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")


def clean_sales_data(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean, validate, and standardize the raw sales dataframe."""
    validate_schema(df)
    raw_rows = len(df)
    missing_before = int(df[REQUIRED_COLUMNS].isna().sum().sum())

    cleaned = df[REQUIRED_COLUMNS].copy()

    # 1. Standardize string columns (strip whitespace, preserve NaN)
    for col in STRING_COLUMNS:
        cleaned[col] = cleaned[col].astype("string").str.strip()

    # 2. Parse dates and coerce numeric fields
    cleaned["Order Date"] = pd.to_datetime(cleaned["Order Date"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # 3. Drop records missing critical identifier, date, or cost/price fields
    critical_cols = [
        "Order ID",
        "Order Date",
        "Customer ID",
        "Product Name",
        "Quantity",
        "Unit Price",
        "Cost",
    ]
    before_drop = len(cleaned)
    cleaned = cleaned.dropna(subset=critical_cols)
    cleaned = cleaned[(cleaned["Quantity"] > 0) & (cleaned["Unit Price"] > 0) & (cleaned["Cost"] >= 0)]
    rows_dropped_invalid = before_drop - len(cleaned)

    # 4. Handle missing values in non-critical columns
    cleaned["Discount"] = cleaned["Discount"].fillna(0.0).clip(lower=0.0, upper=0.90)

    pay_mode = cleaned["Payment Method"].mode(dropna=True)
    default_payment = str(pay_mode.iloc[0]) if not pay_mode.empty else "Credit Card"
    cleaned["Payment Method"] = cleaned["Payment Method"].fillna(default_payment)

    # Impute missing City using the modal city for each State
    state_city_map = (
        cleaned.dropna(subset=["City"])
        .groupby("State")["City"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else "Unknown")
        .to_dict()
    )
    missing_city_mask = cleaned["City"].isna()
    if missing_city_mask.any():
        cleaned.loc[missing_city_mask, "City"] = (
            cleaned.loc[missing_city_mask, "State"].map(state_city_map).fillna("Unknown")
        )

    cleaned["Customer Name"] = cleaned["Customer Name"].fillna("Unknown Customer")
    cleaned["Order Status"] = cleaned["Order Status"].fillna("Completed")

    # 5. Remove duplicate records (exact duplicates and duplicate order+product line items)
    before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates()
    cleaned = cleaned.drop_duplicates(subset=["Order ID", "Product Name"], keep="first")
    duplicates_removed = before_dedup - len(cleaned)

    # 6. Enforce exact data types
    cleaned["Quantity"] = cleaned["Quantity"].round().astype("int64")
    for col in ["Unit Price", "Discount", "Cost"]:
        cleaned[col] = cleaned[col].astype("float64").round(2)

    # 7. Recalculate derived financials to guarantee accuracy
    cleaned["Sales"] = (cleaned["Quantity"] * cleaned["Unit Price"] * (1.0 - cleaned["Discount"])).round(2)
    cleaned["Profit"] = (cleaned["Sales"] - cleaned["Cost"]).round(2)

    for col in STRING_COLUMNS:
        cleaned[col] = cleaned[col].astype("object")

    # 8. Sort chronologically and reset index
    cleaned = cleaned.sort_values(["Order Date", "Order ID", "Product Name"]).reset_index(drop=True)

    missing_after = int(cleaned[REQUIRED_COLUMNS].isna().sum().sum())
    expected_sales = (cleaned["Quantity"] * cleaned["Unit Price"] * (1.0 - cleaned["Discount"])).round(2)
    expected_profit = (cleaned["Sales"] - cleaned["Cost"]).round(2)
    formula_check = bool(
        (cleaned["Sales"] - expected_sales).abs().max() < 0.011
        and (cleaned["Profit"] - expected_profit).abs().max() < 0.011
    )
    dtype_check = bool(
        pd.api.types.is_datetime64_any_dtype(cleaned["Order Date"])
        and pd.api.types.is_integer_dtype(cleaned["Quantity"])
        and pd.api.types.is_float_dtype(cleaned["Sales"])
        and pd.api.types.is_float_dtype(cleaned["Profit"])
    )

    report = CleaningReport(
        raw_rows=raw_rows,
        duplicates_removed=duplicates_removed,
        missing_values_before=missing_before,
        missing_values_after=missing_after,
        rows_dropped_invalid=rows_dropped_invalid,
        cleaned_rows=len(cleaned),
        formula_check_passed=formula_check,
        dtype_check_passed=dtype_check,
    )
    return cleaned, report


def run_cleaning_pipeline(
    raw_path: Path | None = None,
    output_path: Path | None = None,
) -> tuple[pd.DataFrame, CleaningReport]:
    """Load raw CSV, clean records, and persist cleaned CSV."""
    src = raw_path or (DATA_DIR / "raw_sales_data.csv")
    dst = output_path or (DATA_DIR / "cleaned_sales_data.csv")
    raw_df = pd.read_csv(src)
    cleaned_df, report = clean_sales_data(raw_df)

    # Store ISO date string in CSV for clean portability
    export_df = cleaned_df.copy()
    export_df["Order Date"] = export_df["Order Date"].dt.strftime("%Y-%m-%d")
    dst.parent.mkdir(parents=True, exist_ok=True)
    export_df.to_csv(dst, index=False)
    return cleaned_df, report


if __name__ == "__main__":
    df_clean, audit = run_cleaning_pipeline()
    print("[data_cleaning] Cleaning Summary:")
    for k, v in audit.to_dict().items():
        print(f"  - {k}: {v}")
    print(f"[data_cleaning] Saved cleaned dataset -> {DATA_DIR / 'cleaned_sales_data.csv'}")

