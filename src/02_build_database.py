"""
Step 2 - Load the cleaned transactions into a SQLite database.

Analysis in this project is deliberately split across two layers:

    SQL     aggregation - grouping, joining, window functions, ranking
    Python  orchestration, statistics, segmentation logic and charting

That split mirrors how analytics work is usually done in practice, and it keeps
the heavy row-wise aggregation in the engine built for it. Every query used by
the two business questions lives as a readable .sql file in sql/.

Creates:
    data/processed/retail.db    table `transactions` (+ indexes and two views)

Usage:
    python src/02_build_database.py
"""

from pathlib import Path
import sqlite3
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "processed" / "transactions_clean.csv.gz"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail.db"

SCHEMA = """
DROP TABLE IF EXISTS transactions;

CREATE TABLE transactions (
    invoice       TEXT    NOT NULL,
    stock_code    TEXT    NOT NULL,
    description   TEXT,
    quantity      INTEGER NOT NULL,
    price         REAL    NOT NULL,
    revenue       REAL    NOT NULL,
    invoice_date  TEXT    NOT NULL,   -- ISO 8601
    invoice_month TEXT    NOT NULL,   -- YYYY-MM
    customer_id   INTEGER,            -- NULL for guest checkouts
    country       TEXT    NOT NULL,
    is_return     INTEGER NOT NULL    -- 1 = cancellation line, 0 = sale
);

CREATE INDEX idx_tx_customer ON transactions (customer_id);
CREATE INDEX idx_tx_product  ON transactions (stock_code);
CREATE INDEX idx_tx_month    ON transactions (invoice_month);
CREATE INDEX idx_tx_country  ON transactions (country);
CREATE INDEX idx_tx_return   ON transactions (is_return);

-- Convenience views so queries read cleanly.
DROP VIEW IF EXISTS sales;
CREATE VIEW sales AS
    SELECT * FROM transactions WHERE is_return = 0;

DROP VIEW IF EXISTS returns;
CREATE VIEW returns AS
    SELECT * FROM transactions WHERE is_return = 1;
"""


def main() -> None:
    if not CLEAN_PATH.exists():
        print(
            f"Cleaned data not found at {CLEAN_PATH}\nRun: python src/01_clean_data.py",
            file=sys.stderr,
        )
        raise SystemExit(1)

    print(f"Reading {CLEAN_PATH.name} ...")
    df = pd.read_csv(CLEAN_PATH, compression="gzip", parse_dates=["InvoiceDate"])

    # Map the pandas column names onto the SQL schema's snake_case names.
    out = pd.DataFrame({
        "invoice": df["Invoice"],
        "stock_code": df["StockCode"],
        "description": df["Description"],
        "quantity": df["Quantity"],
        "price": df["Price"],
        "revenue": df["Revenue"],
        "invoice_date": df["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "invoice_month": df["InvoiceMonth"],
        "customer_id": df["CustomerID"].astype("Int64"),
        "country": df["Country"],
        "is_return": df["IsReturn"].astype(int),
    })

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    print(f"Writing {len(out):,} rows to {DB_PATH.name} ...")
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA)
        out.to_sql("transactions", conn, if_exists="append", index=False, chunksize=50_000)
        conn.commit()

        checks = {
            "rows in transactions": "SELECT COUNT(*) FROM transactions",
            "sale lines": "SELECT COUNT(*) FROM sales",
            "return lines": "SELECT COUNT(*) FROM returns",
            "distinct customers": "SELECT COUNT(DISTINCT customer_id) FROM transactions",
            "distinct products": "SELECT COUNT(DISTINCT stock_code) FROM transactions",
        }
        print("\nVerification:")
        for label, query in checks.items():
            value = conn.execute(query).fetchone()[0]
            print(f"  {label:<22}{value:>12,}")

        net = conn.execute("SELECT ROUND(SUM(revenue), 2) FROM transactions").fetchone()[0]
        print(f"  {'net revenue (GBP)':<22}{net:>12,.2f}")

    print(f"\nDatabase ready: {DB_PATH.relative_to(PROJECT_ROOT)} "
          f"({DB_PATH.stat().st_size / 1_000_000:.1f} MB)")


if __name__ == "__main__":
    main()
