"""SQLite database builder and SQL analytics runner.

Creates a normalized relational schema (customers, products, locations, orders)
plus a denormalized analytical view (v_sales_master) from the cleaned dataset,
and executes documented SQL queries from sql_queries.sql.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "sales_bi.db"
DEFAULT_SQL_PATH = PROJECT_ROOT / "sql_queries.sql"

SCHEMA_SQL = """
DROP VIEW IF EXISTS v_sales_master;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS locations;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    first_order_date TEXT NOT NULL
);

CREATE TABLE products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL,
    catalog_unit_price REAL NOT NULL
);

CREATE TABLE locations (
    location_id INTEGER PRIMARY KEY AUTOINCREMENT,
    region TEXT NOT NULL,
    state TEXT NOT NULL,
    city TEXT NOT NULL,
    UNIQUE(region, state, city)
);

CREATE TABLE orders (
    line_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    product_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    sales REAL NOT NULL,
    discount REAL NOT NULL,
    cost REAL NOT NULL,
    profit REAL NOT NULL,
    payment_method TEXT NOT NULL,
    order_status TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    FOREIGN KEY (product_id) REFERENCES products (product_id),
    FOREIGN KEY (location_id) REFERENCES locations (location_id)
);

CREATE INDEX idx_orders_date ON orders (order_date);
CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_orders_product ON orders (product_id);
CREATE INDEX idx_orders_location ON orders (location_id);
CREATE INDEX idx_orders_order_id ON orders (order_id);

CREATE VIEW v_sales_master AS
SELECT
    o.order_id AS "Order ID",
    o.order_date AS "Order Date",
    c.customer_id AS "Customer ID",
    c.customer_name AS "Customer Name",
    p.product_name AS "Product Name",
    p.category AS "Category",
    p.subcategory AS "Subcategory",
    l.region AS "Region",
    l.state AS "State",
    l.city AS "City",
    o.quantity AS "Quantity",
    o.unit_price AS "Unit Price",
    o.sales AS "Sales",
    o.discount AS "Discount",
    o.cost AS "Cost",
    o.profit AS "Profit",
    o.payment_method AS "Payment Method",
    o.order_status AS "Order Status"
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN products p ON o.product_id = p.product_id
INNER JOIN locations l ON o.location_id = l.location_id;
"""


@dataclass
class NamedSQLQuery:
    """Represents a single parsed SQL query from sql_queries.sql."""

    query_id: str
    title: str
    purpose: str
    sql: str


def build_sqlite_database(
    cleaned_df: pd.DataFrame,
    db_path: Path | None = None,
) -> Path:
    """Populate the normalized SQLite database from a cleaned sales dataframe."""
    target_db = db_path or DEFAULT_DB_PATH
    target_db.parent.mkdir(parents=True, exist_ok=True)

    df = cleaned_df.copy()
    df["Order Date"] = pd.to_datetime(df["Order Date"]).dt.strftime("%Y-%m-%d")

    with sqlite3.connect(target_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)

        # 1. Insert customers
        customers_df = (
            df.groupby("Customer ID", as_index=False)
            .agg(
                customer_name=("Customer Name", "first"),
                first_order_date=("Order Date", "min"),
            )
            .rename(columns={"Customer ID": "customer_id"})
        )
        customers_df.to_sql("customers", conn, if_exists="append", index=False)

        # 2. Insert products
        products_df = (
            df.groupby("Product Name", as_index=False)
            .agg(
                category=("Category", "first"),
                subcategory=("Subcategory", "first"),
                catalog_unit_price=("Unit Price", "mean"),
            )
            .rename(columns={"Product Name": "product_name"})
        )
        products_df["catalog_unit_price"] = products_df["catalog_unit_price"].round(2)
        products_df.to_sql("products", conn, if_exists="append", index=False)

        # 3. Insert locations
        locations_df = (
            df[["Region", "State", "City"]]
            .drop_duplicates()
            .rename(columns={"Region": "region", "State": "state", "City": "city"})
        )
        locations_df.to_sql("locations", conn, if_exists="append", index=False)

        # 4. Map foreign keys back to orders
        prod_lookup = pd.read_sql("SELECT product_id, product_name FROM products", conn)
        loc_lookup = pd.read_sql("SELECT location_id, region, state, city FROM locations", conn)

        orders_merged = df.merge(
            prod_lookup, left_on="Product Name", right_on="product_name", how="left"
        ).merge(
            loc_lookup,
            left_on=["Region", "State", "City"],
            right_on=["region", "state", "city"],
            how="left",
        )

        orders_table = orders_merged[
            [
                "Order ID",
                "Order Date",
                "Customer ID",
                "product_id",
                "location_id",
                "Quantity",
                "Unit Price",
                "Sales",
                "Discount",
                "Cost",
                "Profit",
                "Payment Method",
                "Order Status",
            ]
        ].rename(
            columns={
                "Order ID": "order_id",
                "Order Date": "order_date",
                "Customer ID": "customer_id",
                "Quantity": "quantity",
                "Unit Price": "unit_price",
                "Sales": "sales",
                "Discount": "discount",
                "Cost": "cost",
                "Profit": "profit",
                "Payment Method": "payment_method",
                "Order Status": "order_status",
            }
        )
        orders_table.to_sql("orders", conn, if_exists="append", index=False)
        conn.commit()

    return target_db


def parse_sql_queries(sql_file: Path | None = None) -> list[NamedSQLQuery]:
    """Parse annotated queries from sql_queries.sql."""
    path = sql_file or DEFAULT_SQL_PATH
    content = path.read_text(encoding="utf-8")
    pattern = re.compile(r"^--\s*(Query\s+\d+):\s*(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(content))

    queries: list[NamedSQLQuery] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
        block = content[start:end].strip()

        purpose = ""
        sql_lines = []
        for line in block.splitlines():
            if line.strip().startswith("-- Purpose:"):
                purpose = line.strip().removeprefix("-- Purpose:").strip()
            elif not line.strip().startswith("--"):
                sql_lines.append(line)

        sql_text = "\n".join(sql_lines).strip()
        queries.append(
            NamedSQLQuery(
                query_id=match.group(1).strip(),
                title=match.group(2).strip(),
                purpose=purpose,
                sql=sql_text,
            )
        )
    return queries


def execute_sql_query(sql: str, db_path: Path | None = None) -> pd.DataFrame:
    """Execute a read-only SQL query against the SQLite database."""
    target_db = db_path or DEFAULT_DB_PATH
    with sqlite3.connect(target_db) as conn:
        return pd.read_sql_query(sql, conn)


def run_all_sample_queries(
    db_path: Path | None = None,
    sql_file: Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Run all documented queries in sql_queries.sql and return results keyed by query ID."""
    queries = parse_sql_queries(sql_file)
    results: dict[str, pd.DataFrame] = {}
    for q in queries:
        results[f"{q.query_id}: {q.title}"] = execute_sql_query(q.sql, db_path=db_path)
    return results


if __name__ == "__main__":
    cleaned_csv = DATA_DIR / "cleaned_sales_data.csv"
    df_cleaned = pd.read_csv(cleaned_csv)
    db_file = build_sqlite_database(df_cleaned)
    print(f"[database] Built normalized SQLite database -> {db_file}")

    all_results = run_all_sample_queries(db_path=db_file)
    print(f"[database] Executed {len(all_results)} SQL queries successfully:")
    for name, res in all_results.items():
        print(f"  - {name} ({len(res)} rows)")

