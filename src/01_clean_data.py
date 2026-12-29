"""
Step 1 - Clean the raw transaction data and cache it as CSV.

Reads both worksheets of the raw Excel workbook ("Year 2009-2010" and
"Year 2010-2011"), applies the cleaning rules documented below, prints a
data-quality report, and writes two cached outputs:

    data/processed/transactions_clean.csv.gz   every valid line, sales + returns
    data/processed/data_quality_report.csv     row counts dropped at each stage

Cleaning rules and the reasoning behind each one
------------------------------------------------
1. Column names are normalised ("Customer ID" -> "CustomerID") so the rest of
   the pipeline can use attribute access.
2. `Invoice` is cast to string. Cancelled orders are recorded as a separate
   invoice whose number is prefixed with "C" and whose Quantity is negative,
   so the prefix is the authoritative return flag.
3. Exact duplicate rows are dropped. The source export contains a small number
   of repeated lines which would otherwise double-count revenue.
4. Non-product lines are separated out. Alongside real stock codes (5 digits,
   sometimes with a letter suffix) the workbook records service and admin
   lines - postage (POST, DOT, C2), manual adjustments (M, ADJUST), bank
   charges, Amazon fees, carriage, samples and test rows. These are not
   merchandise, so they are excluded from product and revenue analysis.
5. Rows with a non-positive Price are dropped. These are write-offs and
   bad-debt adjustments rather than trade, and a zero price would distort
   average order value.
6. `Revenue = Quantity * Price`. Because returns carry a negative Quantity,
   summing Revenue yields *net* revenue directly.
7. Rows with no CustomerID are kept (they are genuine revenue) but flagged, so
   customer-level analysis can exclude them - roughly a fifth of lines are
   guest/untracked checkouts and cannot be attributed to a customer.

Usage:
    python src/01_clean_data.py
"""

from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "online_retail_II.xlsx"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CLEAN_PATH = PROCESSED_DIR / "transactions_clean.csv.gz"
REPORT_PATH = PROCESSED_DIR / "data_quality_report.csv"

# A real merchandise code is 5 digits with an optional letter suffix (e.g. 85123A).
PRODUCT_CODE_RE = re.compile(r"^\d{5}[A-Z]*$")


def load_raw() -> pd.DataFrame:
    """Read and stack both yearly worksheets."""
    if not RAW_PATH.exists():
        print(
            f"Raw file not found at {RAW_PATH}\nRun: python src/00_download_data.py",
            file=sys.stderr,
        )
        raise SystemExit(1)

    print(f"Reading {RAW_PATH.name} (~46 MB, takes a minute)...")
    sheets = pd.read_excel(RAW_PATH, sheet_name=None, engine="openpyxl")

    frames = []
    for name, frame in sheets.items():
        frame = frame.copy()
        frame["SourceSheet"] = name
        frames.append(frame)
        print(f"  {name}: {len(frame):,} rows")

    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply the cleaning rules, returning the clean frame and a stage-by-stage report."""
    stages: list[dict] = []

    def log(stage: str, frame: pd.DataFrame, note: str = "") -> None:
        stages.append({"stage": stage, "rows": len(frame), "note": note})

    log("raw rows loaded", df)

    df = df.rename(columns={"Customer ID": "CustomerID"})

    # --- Types and whitespace -------------------------------------------------
    df["Invoice"] = df["Invoice"].astype(str).str.strip().str.upper()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    df["Description"] = df["Description"].astype(str).str.strip()
    df["Country"] = df["Country"].astype(str).str.strip()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # --- Duplicates -----------------------------------------------------------
    before = len(df)
    df = df.drop_duplicates()
    log("after dropping exact duplicates", df, f"removed {before - len(df):,}")

    # --- Missing essentials ---------------------------------------------------
    before = len(df)
    df = df.dropna(subset=["Invoice", "StockCode", "Quantity", "Price", "InvoiceDate"])
    log("after dropping rows missing key fields", df, f"removed {before - len(df):,}")

    # --- Flags ----------------------------------------------------------------
    df["IsReturn"] = df["Invoice"].str.startswith("C")
    df["IsProduct"] = df["StockCode"].str.match(PRODUCT_CODE_RE).fillna(False)
    df["HasCustomer"] = df["CustomerID"].notna()

    non_product_codes = sorted(df.loc[~df["IsProduct"], "StockCode"].unique())
    print(f"\nNon-product / service codes found ({len(non_product_codes)}):")
    print("  " + ", ".join(non_product_codes[:25]) + (" ..." if len(non_product_codes) > 25 else ""))

    before = len(df)
    df = df[df["IsProduct"]].copy()
    log("after removing non-product service lines", df, f"removed {before - len(df):,}")

    # --- Price sanity ---------------------------------------------------------
    before = len(df)
    df = df[df["Price"] > 0].copy()
    log("after dropping non-positive prices", df, f"removed {before - len(df):,}")

    # A positive-quantity line on a cancellation invoice, or a negative quantity
    # on a normal invoice, is internally inconsistent - drop the handful present.
    before = len(df)
    consistent = (df["IsReturn"] & (df["Quantity"] < 0)) | (~df["IsReturn"] & (df["Quantity"] > 0))
    df = df[consistent].copy()
    log("after dropping quantity/invoice-sign mismatches", df, f"removed {before - len(df):,}")

    # --- Derived fields -------------------------------------------------------
    df["Revenue"] = (df["Quantity"] * df["Price"]).round(2)
    df["InvoiceMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["CustomerID"] = df["CustomerID"].astype("Int64")

    df = df[
        [
            "Invoice", "StockCode", "Description", "Quantity", "Price", "Revenue",
            "InvoiceDate", "InvoiceMonth", "CustomerID", "Country",
            "IsReturn", "HasCustomer", "SourceSheet",
        ]
    ].sort_values("InvoiceDate").reset_index(drop=True)

    return df, pd.DataFrame(stages)


def report(df: pd.DataFrame) -> None:
    """Print the headline shape of the cleaned dataset."""
    sales = df[~df["IsReturn"]]
    returns = df[df["IsReturn"]]

    print("\n" + "=" * 68)
    print("CLEANED DATASET SUMMARY")
    print("=" * 68)
    print(f"Rows                 {len(df):>14,}")
    print(f"Date range           {df['InvoiceDate'].min():%Y-%m-%d} to {df['InvoiceDate'].max():%Y-%m-%d}")
    print(f"Unique invoices      {df['Invoice'].nunique():>14,}")
    print(f"Unique products      {df['StockCode'].nunique():>14,}")
    print(f"Unique customers     {df['CustomerID'].nunique():>14,}")
    print(f"Countries            {df['Country'].nunique():>14,}")
    print(f"Lines without a customer id {(~df['HasCustomer']).sum():>7,} "
          f"({(~df['HasCustomer']).mean():.1%})")
    print("-" * 68)
    print(f"Gross revenue (sales only)   GBP {sales['Revenue'].sum():>16,.2f}")
    print(f"Returned value               GBP {returns['Revenue'].sum():>16,.2f}")
    print(f"Net revenue                  GBP {df['Revenue'].sum():>16,.2f}")
    print(f"Return rate (value)              {abs(returns['Revenue'].sum()) / sales['Revenue'].sum():>15.2%}")
    print("=" * 68)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    raw = load_raw()
    clean_df, stages = clean(raw)

    print("\nCleaning stages:")
    print(stages.to_string(index=False))

    report(clean_df)

    clean_df.to_csv(CLEAN_PATH, index=False, compression="gzip")
    stages.to_csv(REPORT_PATH, index=False)
    print(f"\nWrote {CLEAN_PATH.relative_to(PROJECT_ROOT)} "
          f"({CLEAN_PATH.stat().st_size / 1_000_000:.1f} MB)")
    print(f"Wrote {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
