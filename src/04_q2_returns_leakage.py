"""
Step 4 - Business question 2.

    "Finance says we are losing GBP 723k a year to returns. Is that figure real,
     and where should operations actually intervene?"

Method
------
1. Measure the headline return rate by VALUE (returned GBP / gross GBP), since
   that is what reaches the margin, rather than by line count.
2. Separate genuine returns from rapid order-entry reversals
   (sql/q2_order_entry_reversals.sql): a cancellation whose sale line matches on
   customer, stock code and exact quantity inside 24 hours is a keying
   correction, not a customer sending goods back. Restating the headline on this
   basis is the core finding of this question.
3. Test how concentrated the remainder is - across products, across markets and
   across individual return lines - so that intervention can be targeted rather
   than company-wide.

Outputs (outputs/tables/)
    q2_returns_summary.csv        headline vs restated return rate
    q2_returns_monthly.csv        return rate by month
    q2_returns_by_product.csv     per-SKU return rates (traded SKUs only)
    q2_returns_by_country.csv     per-market return rates
    q2_order_entry_reversals.csv  every detected reversal
    q2_return_concentration.csv   share of return value held by the top N SKUs
    q2_chronic_products.csv       SKUs with a genuine, repeat return problem
    q2_returns_by_product_family.csv  variants rolled up to the stock-code root
    q2_worst_family_variants.csv  variant-level detail for the worst family
    q2_top_products.csv           top sellers, for portfolio context

Usage:
    python src/04_q2_returns_leakage.py
"""

from pathlib import Path
import sqlite3
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail.db"
SQL_DIR = PROJECT_ROOT / "sql"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"

# A SKU is "chronic" when returns are spread across many separate orders rather
# than caused by one bad order, and the rate is well above the company baseline.
CHRONIC_MIN_RETURN_ORDERS = 5
CHRONIC_MIN_RATE_PCT = 8.0
CHRONIC_MIN_RETURNED_VALUE = 1_000


def run(conn: sqlite3.Connection, name: str) -> pd.DataFrame:
    return pd.read_sql_query((SQL_DIR / name).read_text(), conn)


def main() -> None:
    if not DB_PATH.exists():
        print("Database not found.\nRun: python src/02_build_database.py", file=sys.stderr)
        raise SystemExit(1)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    print("=" * 72)
    print("BUSINESS QUESTION 2 - How much is really lost to returns?")
    print("=" * 72)

    gross, returned = conn.execute(
        "SELECT (SELECT SUM(revenue) FROM sales), (SELECT ABS(SUM(revenue)) FROM returns)"
    ).fetchone()
    headline_rate = 100 * returned / gross

    print(f"Gross revenue           GBP {gross:>14,.2f}")
    print(f"Returned value          GBP {returned:>14,.2f}")
    print(f"Headline return rate        {headline_rate:>13.2f}%")

    # ---- 1. Split reversals out of the returns figure --------------------------
    reversals = run(conn, "q2_order_entry_reversals.sql")
    reversed_value = float(reversals["reversed_value"].sum())
    genuine_value = returned - reversed_value

    # Restating the rate also removes the reversed sale from the denominator:
    # the order never really happened, so it should not inflate gross revenue.
    restated_gross = gross - reversed_value
    restated_rate = 100 * genuine_value / restated_gross

    print("\n--- Finding 1: half the 'returns' figure is order-entry reversal ---")
    print(f"Reversal lines detected          {len(reversals):>10,}")
    print(f"Reversed value              GBP {reversed_value:>14,.2f} "
          f"({100 * reversed_value / returned:.1f}% of returned value)")
    print(f"Genuine returned value      GBP {genuine_value:>14,.2f}")
    print(f"Restated return rate             {restated_rate:>10.2f}%  "
          f"(vs {headline_rate:.2f}% headline)")

    top_two = reversals.head(2)
    if len(top_two) == 2:
        print(f"\nThe two largest reversals alone account for "
              f"GBP {top_two['reversed_value'].sum():,.2f} "
              f"({100 * top_two['reversed_value'].sum() / returned:.1f}% of all returned value):")
        for _, row in top_two.iterrows():
            print(f"  {row.original_invoice} -> {row.return_invoice}  "
                  f"{row.description[:34]:<34} {row.quantity:>7,} units  "
                  f"GBP {row.reversed_value:>11,.2f}  reversed after {row.hours_to_reverse:.1f}h")

    summary = pd.DataFrame([{
        "gross_revenue": round(gross, 2),
        "returned_value": round(returned, 2),
        "headline_return_rate_pct": round(headline_rate, 2),
        "reversal_lines": len(reversals),
        "reversed_value": round(reversed_value, 2),
        "reversed_share_of_returns_pct": round(100 * reversed_value / returned, 2),
        "genuine_returned_value": round(genuine_value, 2),
        "restated_gross_revenue": round(restated_gross, 2),
        "restated_return_rate_pct": round(restated_rate, 2),
    }])

    # ---- 2. Concentration across products --------------------------------------
    by_product_all = pd.read_sql_query(
        """
        SELECT stock_code, MAX(description) AS description,
               ABS(SUM(revenue))            AS returned_value,
               COUNT(DISTINCT invoice)      AS return_orders
        FROM returns GROUP BY stock_code ORDER BY returned_value DESC
        """,
        conn,
    )
    total_return_value = by_product_all["returned_value"].sum()
    conc_rows = []
    for n in (1, 5, 10, 25, 50, 100, 250):
        share = 100 * by_product_all["returned_value"].head(n).sum() / total_return_value
        conc_rows.append({"top_n_skus": n, "share_of_returned_value_pct": round(share, 2)})
    concentration = pd.DataFrame(conc_rows)

    print("\n--- Finding 2: the remainder is concentrated, not company-wide ---")
    print(f"SKUs with at least one return: {len(by_product_all):,}")
    for _, row in concentration.iterrows():
        print(f"  Top {int(row.top_n_skus):>3,} SKUs -> {row.share_of_returned_value_pct:>5.1f}% of returned value")

    # ---- 3. Chronic offenders (genuine, repeat problems) -----------------------
    by_product = run(conn, "q2_returns_by_product.sql")
    reversal_value_by_sku = reversals.groupby("stock_code")["reversed_value"].sum()
    by_product["reversed_value"] = (
        by_product["stock_code"].map(reversal_value_by_sku).fillna(0).round(2)
    )
    by_product["genuine_returned_value"] = (
        by_product["returned_value"] - by_product["reversed_value"]
    ).round(2)
    by_product["genuine_return_rate_pct"] = (
        100 * by_product["genuine_returned_value"]
        / (by_product["gross_revenue"] - by_product["reversed_value"]).replace(0, np.nan)
    ).round(2)
    by_product["return_orders"] = by_product["stock_code"].map(
        by_product_all.set_index("stock_code")["return_orders"]
    ).fillna(0).astype(int)

    chronic = by_product[
        (by_product["return_orders"] >= CHRONIC_MIN_RETURN_ORDERS)
        & (by_product["genuine_return_rate_pct"] >= CHRONIC_MIN_RATE_PCT)
        & (by_product["genuine_returned_value"] >= CHRONIC_MIN_RETURNED_VALUE)
    ].sort_values("genuine_returned_value", ascending=False)

    print(f"\n--- Finding 3: {len(chronic)} SKUs have a chronic, genuine return problem ---")
    print(f"(>= {CHRONIC_MIN_RETURN_ORDERS} separate returning orders, "
          f">= {CHRONIC_MIN_RATE_PCT}% genuine rate, >= GBP {CHRONIC_MIN_RETURNED_VALUE:,} returned)")
    print(chronic[[
        "stock_code", "description", "orders", "return_orders",
        "gross_revenue", "genuine_returned_value", "genuine_return_rate_pct",
    ]].head(12).to_string(index=False))
    print(f"\nCombined genuine leakage from these {len(chronic)} SKUs: "
          f"GBP {chronic['genuine_returned_value'].sum():,.2f} "
          f"({100 * chronic['genuine_returned_value'].sum() / genuine_value:.1f}% of genuine returns)")

    # ---- 3b. Product families: one bad variant, or a faulty product? -----------
    families = run(conn, "q2_returns_by_product_family.sql")
    baseline = headline_rate

    print("\n--- Finding 3b: one product family is faulty across every variant ---")
    print(f"Company baseline return rate: {baseline:.2f}%")
    print(families.head(6)[[
        "family_code", "variants", "example_description", "orders",
        "gross_revenue", "returned_value", "return_rate_pct",
    ]].to_string(index=False))

    if not families.empty:
        worst_family = families.iloc[0]
        variants = pd.read_sql_query(
            """
            SELECT stock_code, MAX(description) AS description,
                   COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END) AS orders,
                   ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2) AS gross_revenue,
                   ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
                   ROUND(100.0 * ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END))
                         / NULLIF(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 0), 2)
                                                                             AS return_rate_pct
            FROM transactions
            WHERE SUBSTR(stock_code, 1, 5) = ?
            GROUP BY stock_code
            HAVING gross_revenue > 0
            ORDER BY returned_value DESC
            """,
            conn,
            params=(worst_family.family_code,),
        )
        print(f"\nEvery variant of family {worst_family.family_code} "
              f"({worst_family.return_rate_pct:.1f}% overall, "
              f"{worst_family.return_rate_pct / baseline:.1f}x baseline):")
        print(variants.to_string(index=False))
        print("A high rate on one colourway would be a merchandising miss; a high rate on\n"
              "every colourway points at the product itself.")
    else:
        variants = pd.DataFrame()

    # ---- 4. Markets -------------------------------------------------------------
    by_country = run(conn, "q2_returns_by_country.sql")
    uk_rate = float(by_country.loc[by_country["country"] == "United Kingdom", "return_rate_pct"].iloc[0])
    worst = by_country[by_country["gross_revenue"] >= 25_000].nlargest(5, "return_rate_pct")

    print("\n--- Finding 4: a few markets return far more than the UK baseline ---")
    print(f"UK baseline return rate: {uk_rate:.2f}%")
    print(worst[["country", "orders", "gross_revenue", "returned_value", "return_rate_pct"]]
          .to_string(index=False))

    monthly = run(conn, "q2_returns_monthly.sql")

    # ---- Write -------------------------------------------------------------------
    outputs = {
        "q2_returns_summary.csv": summary,
        "q2_returns_monthly.csv": monthly,
        "q2_returns_by_product.csv": by_product,
        "q2_returns_by_country.csv": by_country,
        "q2_order_entry_reversals.csv": reversals,
        "q2_return_concentration.csv": concentration,
        "q2_chronic_products.csv": chronic,
        "q2_returns_by_product_family.csv": families,
        "q2_worst_family_variants.csv": variants,
        "q2_top_products.csv": run(conn, "q2_top_products.sql"),
    }
    print()
    for name, frame in outputs.items():
        path = TABLES_DIR / name
        frame.to_csv(path, index=False)
        print(f"Wrote {path.relative_to(PROJECT_ROOT)}  ({len(frame):,} rows)")

    conn.close()


if __name__ == "__main__":
    main()
