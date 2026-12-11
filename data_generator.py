"""Synthetic sales dataset generator for the Sales Performance & BI Dashboard.

Generates >= 5,000 realistic B2B/retail order line items with intentional
business dynamics (seasonality, customer cohorts, declining product lines,
and loss-making categories/subcategories) plus controlled raw imperfections
(duplicates and missing values) for the data cleaning pipeline.

NOTE: All records are 100% synthetic sample data created for portfolio and
analytical demonstration purposes.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"

SYNTHETIC_NOTICE = (
    "SYNTHETIC SAMPLE DATA: Generated programmatically for Business Intelligence "
    "portfolio demonstration. Names, transactions, and financials are fictional."
)

# Realistic US geographic hierarchy: Region -> State -> Cities
GEO_HIERARCHY: dict[str, dict[str, list[str]]] = {
    "West": {
        "California": ["Los Angeles", "San Francisco", "San Diego", "San Jose"],
        "Washington": ["Seattle", "Tacoma", "Bellevue"],
        "Oregon": ["Portland", "Eugene"],
        "Colorado": ["Denver", "Colorado Springs"],
        "Arizona": ["Phoenix", "Tucson"],
        "Nevada": ["Las Vegas", "Reno"],
    },
    "East": {
        "New York": ["New York City", "Buffalo", "Rochester"],
        "Massachusetts": ["Boston", "Cambridge", "Worcester"],
        "Pennsylvania": ["Philadelphia", "Pittsburgh"],
        "New Jersey": ["Newark", "Jersey City"],
        "Virginia": ["Richmond", "Arlington"],
        "Maryland": ["Baltimore", "Bethesda"],
    },
    "Central": {
        "Texas": ["Austin", "Dallas", "Houston", "San Antonio"],
        "Illinois": ["Chicago", "Naperville", "Aurora"],
        "Ohio": ["Columbus", "Cleveland", "Cincinnati"],
        "Michigan": ["Detroit", "Grand Rapids"],
        "Minnesota": ["Minneapolis", "Saint Paul"],
        "Missouri": ["Kansas City", "St. Louis"],
    },
    "South": {
        "Florida": ["Miami", "Orlando", "Tampa", "Jacksonville"],
        "Georgia": ["Atlanta", "Savannah"],
        "North Carolina": ["Charlotte", "Raleigh", "Durham"],
        "Tennessee": ["Nashville", "Memphis"],
        "Alabama": ["Birmingham", "Huntsville"],
        "South Carolina": ["Charleston", "Columbia"],
    },
}

REGION_WEIGHTS = [0.30, 0.28, 0.22, 0.20]  # West, East, Central, South

# Product catalog: (Product Name, Category, Subcategory, Unit Price, Cost Ratio, Trend)
# Trend: 'growth', 'stable', 'decline', 'loss_leader'
PRODUCT_CATALOG: list[tuple[str, str, str, float, float, str]] = [
    # Technology (high revenue, strong margins)
    ("ProBook 15 Business Laptop", "Technology", "Laptops", 1299.00, 0.68, "growth"),
    ("AeroSlim 14 Ultrabook", "Technology", "Laptops", 1049.00, 0.70, "growth"),
    ("WorkStation X1 Desktop", "Technology", "Desktops", 1599.00, 0.69, "stable"),
    ("UltraWide 34 Curved Monitor", "Technology", "Monitors", 649.00, 0.62, "growth"),
    ("VisionPro 27 4K Monitor", "Technology", "Monitors", 449.00, 0.64, "stable"),
    ("LaserJet Enterprise MFP", "Technology", "Printers", 589.00, 0.66, "stable"),
    ("ColorFlow Compact Printer", "Technology", "Printers", 299.00, 0.72, "decline"),
    ("SmartTab Pro 12 Tablet", "Technology", "Tablets", 749.00, 0.65, "growth"),
    # Accessories (high margin, high volume)
    ("CloudDock USB-C Pro Hub", "Accessories", "Docking & Hubs", 189.00, 0.52, "growth"),
    ("NoiseCancel Pro Headset", "Accessories", "Audio", 249.00, 0.54, "growth"),
    ("ErgoMech Wireless Keyboard", "Accessories", "Peripherals", 139.00, 0.55, "stable"),
    ("PrecisionTrack Wireless Mouse", "Accessories", "Peripherals", 79.00, 0.50, "stable"),
    ("HD Studio Webcam 4K", "Accessories", "Audio", 159.00, 0.58, "growth"),
    ("PowerVault 65W GaN Charger", "Accessories", "Cables & Power", 59.00, 0.48, "stable"),
    ("ThunderLink Braided Cable Pack", "Accessories", "Cables & Power", 34.00, 0.45, "stable"),
    ("Legacy VGA Adapter Kit", "Accessories", "Cables & Power", 29.00, 0.76, "decline"),
    # Office Supplies (steady volume, mixed trends)
    ("Premium Copy Paper Case (10 Reams)", "Office Supplies", "Paper", 58.00, 0.65, "decline"),
    ("Recycled Multipurpose Paper Box", "Office Supplies", "Paper", 46.00, 0.68, "decline"),
    ("Archival Legal Pads (24-Pack)", "Office Supplies", "Paper", 38.00, 0.62, "decline"),
    ("HeavyDuty Spiral Binders (12-Pack)", "Office Supplies", "Binders", 42.00, 0.58, "stable"),
    ("Executive Leatherette Portfolios", "Office Supplies", "Binders", 64.00, 0.55, "stable"),
    ("GelFlow Fine Point Pens (36-Box)", "Office Supplies", "Writing & Filing", 28.00, 0.52, "stable"),
    ("ColorTab Hanging File Folders", "Office Supplies", "Writing & Filing", 35.00, 0.54, "stable"),
    ("Thermal Label Printer Rolls", "Office Supplies", "Labels & Mailing", 49.00, 0.50, "growth"),
    ("Padded Shipping Mailers (100-Pack)", "Office Supplies", "Labels & Mailing", 54.00, 0.56, "growth"),
    ("Basic Desk Calculator", "Office Supplies", "Writing & Filing", 24.00, 0.78, "decline"),
    # Furniture (high freight/cost + aggressive promos -> loss-making category)
    ("Executive Oak Conference Table", "Furniture", "Tables", 1180.00, 0.86, "loss_leader"),
    ("Modular Training Room Table", "Furniture", "Tables", 760.00, 0.88, "loss_leader"),
    ("Standing Adjustable Desk Frame", "Furniture", "Tables", 540.00, 0.84, "loss_leader"),
    ("5-Tier Steel & Wood Bookcase", "Furniture", "Bookcases", 420.00, 0.85, "loss_leader"),
    ("Glass-Front Display Bookcase", "Furniture", "Bookcases", 610.00, 0.87, "loss_leader"),
    ("ErgoMesh Executive Task Chair", "Furniture", "Chairs", 489.00, 0.68, "stable"),
    ("Guest Reception Lounge Chair", "Furniture", "Chairs", 349.00, 0.82, "loss_leader"),
    ("Mobile 3-Drawer File Cabinet", "Furniture", "Storage", 279.00, 0.80, "decline"),
]

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
    "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Christopher", "Karen", "Daniel", "Lisa", "Matthew", "Nancy",
    "Anthony", "Betty", "Mark", "Sandra", "Donald", "Ashley", "Steven", "Kimberly",
    "Andrew", "Emily", "Joshua", "Donna", "Kenneth", "Michelle", "Kevin", "Carol",
    "Brian", "Amanda", "George", "Melissa", "Timothy", "Deborah", "Ronald", "Stephanie",
    "Priya", "Arjun", "Elena", "Carlos", "Mei", "Hiroshi", "Fatima", "Liam",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Patel", "Kim", "Chen", "Singh", "Kowalski", "O'Connor",
]

PAYMENT_METHODS = [
    "Credit Card",
    "Corporate Invoice",
    "Bank Transfer",
    "Debit Card",
    "PayPal",
]
PAYMENT_WEIGHTS = [0.38, 0.24, 0.16, 0.12, 0.10]

ORDER_STATUSES = ["Completed", "Shipped", "Processing", "Returned", "Cancelled"]
STATUS_WEIGHTS = [0.68, 0.20, 0.05, 0.04, 0.03]


def _build_customer_pool(rng: np.random.Generator, num_customers: int = 850) -> pd.DataFrame:
    """Create a deterministic customer directory with geographic home & segment tier."""
    regions = list(GEO_HIERARCHY.keys())
    records = []
    for i in range(1, num_customers + 1):
        cust_id = f"CUST-{i:04d}"
        first = FIRST_NAMES[int(rng.integers(0, len(FIRST_NAMES)))]
        last = LAST_NAMES[int(rng.integers(0, len(LAST_NAMES)))]
        region = str(rng.choice(regions, p=REGION_WEIGHTS))
        states = list(GEO_HIERARCHY[region].keys())
        state = str(rng.choice(states))
        cities = GEO_HIERARCHY[region][state]
        city = str(rng.choice(cities))

        # Segment affects purchase frequency & loyalty:
        # 25% VIP/Frequent, 40% Regular, 35% Occasional/One-time
        tier = str(rng.choice(["vip", "regular", "occasional"], p=[0.25, 0.40, 0.35]))
        # 15% of VIP/regular customers churned (stopped buying after mid-2025) for retention insights
        is_lapsed = bool(tier in ("vip", "regular") and rng.random() < 0.18)

        records.append(
            {
                "Customer ID": cust_id,
                "Customer Name": f"{first} {last}",
                "Region": region,
                "State": state,
                "City": city,
                "tier": tier,
                "is_lapsed": is_lapsed,
            }
        )
    return pd.DataFrame(records)


def _sample_order_date(
    rng: np.random.Generator,
    trend: str,
    is_lapsed: bool,
) -> pd.Timestamp:
    """Sample realistic order date honoring seasonality, weekday bias, and product trends."""
    start = pd.Timestamp("2024-01-01")
    end = pd.Timestamp("2025-07-15") if is_lapsed else pd.Timestamp("2026-11-30")
    total_days = (end - start).days

    while True:
        u = float(rng.random())
        # Bias dates earlier for declining products and later for growth products
        if trend == "decline" and not is_lapsed:
            u = u ** 1.65
        elif trend == "growth" and not is_lapsed:
            u = 1.0 - (1.0 - u) ** 1.45

        candidate = start + pd.Timedelta(days=int(u * total_days))

        # Q4 retail/B2B surge (Oct-Dec), slight Q1 dip (Jan-Feb)
        month = candidate.month
        month_accept = {
            1: 0.72, 2: 0.76, 3: 0.88, 4: 0.86, 5: 0.90, 6: 0.94,
            7: 0.85, 8: 0.89, 9: 0.95, 10: 1.00, 11: 1.00, 12: 1.00,
        }.get(month, 0.95)

        # Weekday bias (higher Mon-Fri B2B volume, lighter weekends)
        weekday_accept = 1.0 if candidate.day_of_week < 5 else 0.58

        if rng.random() <= month_accept * weekday_accept:
            return candidate


def generate_sales_dataset(
    num_records: int = 6000,
    seed: int = 42,
    inject_dirty_records: bool = True,
) -> pd.DataFrame:
    """Generate a realistic synthetic sales dataset with >= 5,000 rows."""
    rng = np.random.default_rng(seed)
    customers = _build_customer_pool(rng, num_customers=850)

    # Weight customer selection by tier so VIPs repeat frequently and occasional buyers rarely
    tier_weights = customers["tier"].map({"vip": 4.2, "regular": 1.6, "occasional": 0.45}).to_numpy()
    tier_weights = tier_weights / tier_weights.sum()

    rows: list[dict] = []
    order_seq = 1

    while len(rows) < num_records:
        cust_idx = int(rng.choice(len(customers), p=tier_weights))
        cust = customers.iloc[cust_idx]

        # Multi-line basket: 76% 1 item, 18% 2 items, 6% 3 items
        basket_size = int(rng.choice([1, 2, 3], p=[0.76, 0.18, 0.06]))
        basket_size = min(basket_size, num_records - len(rows))

        # Pick distinct products for the basket; use the first as the date/trend anchor
        chosen_indices = rng.choice(len(PRODUCT_CATALOG), size=basket_size, replace=False)
        anchor_prod = PRODUCT_CATALOG[int(chosen_indices[0])]
        order_date = _sample_order_date(rng, anchor_prod[5], bool(cust["is_lapsed"]))
        order_id = f"ORD-{order_date.year}-{order_seq:05d}"
        order_seq += 1

        payment_method = str(rng.choice(PAYMENT_METHODS, p=PAYMENT_WEIGHTS))
        order_status = str(rng.choice(ORDER_STATUSES, p=STATUS_WEIGHTS))

        for prod_idx in chosen_indices:
            prod_name, category, subcat, base_price, cost_ratio, trend = PRODUCT_CATALOG[int(prod_idx)]

            # Realistic quantity by category
            if category == "Office Supplies":
                qty = int(rng.integers(1, 10))
            elif category == "Accessories":
                qty = int(rng.integers(1, 7))
            elif category == "Technology":
                qty = int(rng.integers(1, 4))
            else:  # Furniture
                qty = int(rng.integers(1, 5))

            # Subtle +/- 3% catalog price variation across periods
            unit_price = round(base_price * float(rng.uniform(0.97, 1.03)), 2)

            # Discount policy: Furniture loss_leaders get heavy promotional discounts
            if trend == "loss_leader":
                discount = float(rng.choice([0.15, 0.25, 0.30, 0.35, 0.40], p=[0.15, 0.25, 0.25, 0.20, 0.15]))
            elif category == "Technology":
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.15], p=[0.50, 0.25, 0.15, 0.10]))
            elif category == "Accessories":
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.15], p=[0.55, 0.25, 0.15, 0.05]))
            else:
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20], p=[0.42, 0.23, 0.18, 0.12, 0.05]))

            gross_sales = qty * unit_price
            sales = round(gross_sales * (1.0 - discount), 2)

            # Cost is driven by product cost ratio + small fulfillment noise
            unit_cost_noise = float(rng.uniform(0.96, 1.04))
            cost = round(gross_sales * cost_ratio * unit_cost_noise, 2)

            # Returned orders incur return handling cost, reducing profit
            if order_status == "Returned":
                cost = round(cost * 1.15, 2)

            profit = round(sales - cost, 2)

            rows.append(
                {
                    "Order ID": order_id,
                    "Order Date": order_date.strftime("%Y-%m-%d"),
                    "Customer ID": cust["Customer ID"],
                    "Customer Name": cust["Customer Name"],
                    "Product Name": prod_name,
                    "Category": category,
                    "Subcategory": subcat,
                    "Region": cust["Region"],
                    "State": cust["State"],
                    "City": cust["City"],
                    "Quantity": qty,
                    "Unit Price": unit_price,
                    "Sales": sales,
                    "Discount": discount,
                    "Cost": cost,
                    "Profit": profit,
                    "Payment Method": payment_method,
                    "Order Status": order_status,
                }
            )

    df = pd.DataFrame(rows)

    if inject_dirty_records:
        # Inject controlled real-world imperfections (~45 exact duplicates, ~70 isolated nulls)
        dup_sample = df.sample(n=45, random_state=seed)
        df = pd.concat([df, dup_sample], ignore_index=True)

        null_indices_disc = rng.choice(df.index, size=25, replace=False)
        null_indices_pay = rng.choice(df.index, size=25, replace=False)
        null_indices_city = rng.choice(df.index, size=20, replace=False)

        df.loc[null_indices_disc, "Discount"] = np.nan
        df.loc[null_indices_pay, "Payment Method"] = np.nan
        df.loc[null_indices_city, "City"] = np.nan

        # Shuffle rows so duplicates and nulls are distributed throughout
        df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    return df


def save_raw_dataset(df: pd.DataFrame) -> tuple[Path, Path]:
    """Save raw synthetic sales dataset to CSV and multi-sheet Excel files."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = DATA_DIR / "raw_sales_data.csv"
    xlsx_path = DATA_DIR / "raw_sales_data.xlsx"

    df.to_csv(csv_path, index=False)

    metadata_df = pd.DataFrame(
        {
            "Attribute": ["Dataset Nature", "Record Count", "Date Range", "Disclaimer"],
            "Value": [
                "Synthetic Sample Data",
                str(len(df)),
                f"{df['Order Date'].min()} to {df['Order Date'].max()}",
                SYNTHETIC_NOTICE,
            ],
        }
    )
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Sales_Orders", index=False)
        metadata_df.to_excel(writer, sheet_name="Synthetic_Data_Notice", index=False)

    return csv_path, xlsx_path


if __name__ == "__main__":
    raw_df = generate_sales_dataset(num_records=6000, seed=42, inject_dirty_records=True)
    csv_out, xlsx_out = save_raw_dataset(raw_df)
    print(f"[data_generator] {SYNTHETIC_NOTICE}")
    print(f"[data_generator] Generated {len(raw_df):,} raw rows -> {csv_out} & {xlsx_out}")
