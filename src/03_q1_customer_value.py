"""
Step 3 - Business question 1.

    "Our marketing budget is flat next year. Which customers actually drive the
     revenue, and which ones should the retention budget be aimed at?"

Method
------
1. Pull per-customer Recency / Frequency / Monetary figures with SQL
   (sql/q1_customer_rfm_base.sql). Monetary is NET revenue, so a customer who
   returns most of what they buy is not credited with the gross figure.
2. Build a Pareto curve of revenue concentration using SQL window functions
   (sql/q1_revenue_concentration.sql) to show how top-heavy the book is.
3. Score each customer 1-5 on R, F and M using quintiles, then map the
   Recency/Frequency pair onto eleven standard named segments.
4. Size each segment by customers and by net revenue, and quantify the revenue
   sitting in segments that are drifting away ("revenue at risk").

Outputs (outputs/tables/)
    q1_headline_kpis.csv
    q1_monthly_revenue.csv
    q1_revenue_concentration.csv      full Pareto curve
    q1_concentration_checkpoints.csv  the top 1/5/10/20/50% summary
    q1_customer_rfm.csv               one row per customer, scored + segmented
    q1_segment_summary.csv            segment sizes, revenue and revenue at risk
    q1_rfm_heatmap.csv                customer counts across the R x F grid

Usage:
    python src/03_q1_customer_value.py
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

# Standard RFM segment grid, keyed on the two-digit "<R><F>" score string.
# Monetary is used to rank value inside a segment, not to define the segment -
# that keeps the grid two-dimensional and readable.
SEGMENT_MAP = {
    r"[1-2][1-2]": "Hibernating",
    r"[1-2][3-4]": "At Risk",
    r"[1-2]5": "Cannot Lose Them",
    r"3[1-2]": "About to Sleep",
    r"33": "Need Attention",
    r"[3-4][4-5]": "Loyal Customers",
    r"41": "Promising",
    r"51": "New Customers",
    r"[4-5][2-3]": "Potential Loyalists",
    r"5[4-5]": "Champions",
}

# Segments whose defining trait is that a once-valuable customer has gone quiet.
AT_RISK_SEGMENTS = ["At Risk", "Cannot Lose Them", "Hibernating", "About to Sleep"]


def read_sql_file(name: str) -> str:
    return (SQL_DIR / name).read_text()


def run(conn: sqlite3.Connection, name: str) -> pd.DataFrame:
    """Execute a .sql file and return the result as a DataFrame."""
    return pd.read_sql_query(read_sql_file(name), conn)


def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    """Add 1-5 quintile scores and the named segment to the RFM base table."""
    rfm = rfm.copy()

    # Recency is "lower is better", so the labels run 5 -> 1 across the bins.
    rfm["r_score"] = pd.qcut(
        rfm["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]
    ).astype(int)

    # Frequency is heavily tied at 1-2 orders, so rank first to break ties and
    # guarantee five non-empty bins.
    rfm["f_score"] = pd.qcut(
        rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]
    ).astype(int)

    rfm["m_score"] = pd.qcut(
        rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]
    ).astype(int)

    rfm["rfm_score"] = rfm["r_score"].astype(str) + rfm["f_score"].astype(str)
    rfm["segment"] = rfm["rfm_score"].replace(SEGMENT_MAP, regex=True)

    unmapped = rfm.loc[~rfm["segment"].isin(SEGMENT_MAP.values()), "rfm_score"].unique()
    if len(unmapped):
        print(f"WARNING: unmapped RFM scores {unmapped}", file=sys.stderr)

    return rfm


def concentration_checkpoints(curve: pd.DataFrame) -> pd.DataFrame:
    """Read the cumulative revenue share at a few headline customer percentiles."""
    rows = []
    for pct in [1, 5, 10, 20, 50, 80, 100]:
        slice_ = curve[curve["customer_pct"] <= pct]
        if slice_.empty:
            continue
        rows.append({
            "top_customer_pct": pct,
            "customers": int(slice_["revenue_rank"].max()),
            "cumulative_revenue": round(float(slice_["cumulative_revenue"].iloc[-1]), 2),
            "cumulative_revenue_pct": round(float(slice_["cumulative_revenue_pct"].iloc[-1]), 2),
        })
    return pd.DataFrame(rows)


def main() -> None:
    if not DB_PATH.exists():
        print(f"Database not found.\nRun: python src/02_build_database.py", file=sys.stderr)
        raise SystemExit(1)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    # ---- Context -------------------------------------------------------------
    kpis = run(conn, "q1_headline_kpis.sql")
    monthly = run(conn, "q1_monthly_revenue.sql")

    print("=" * 72)
    print("BUSINESS QUESTION 1 - Where does the revenue come from?")
    print("=" * 72)
    k = kpis.iloc[0]
    print(f"Period            {k.first_date[:10]} to {k.last_date[:10]}")
    print(f"Net revenue       GBP {k.net_revenue:,.2f}")
    print(f"Orders            {k.orders:,}")
    print(f"Customers         {k.customers:,}  (identifiable)")
    print(f"Avg order value   GBP {k.avg_order_value:,.2f}")

    # ---- Revenue concentration ------------------------------------------------
    curve = run(conn, "q1_revenue_concentration.sql")
    checkpoints = concentration_checkpoints(curve)

    print("\n--- Revenue concentration (Pareto) ---")
    for _, row in checkpoints.iterrows():
        print(f"  Top {row.top_customer_pct:>3.0f}% of customers "
              f"({row.customers:>5,}) -> {row.cumulative_revenue_pct:>6.2f}% of net revenue")

    # ---- RFM ------------------------------------------------------------------
    rfm = score_rfm(run(conn, "q1_customer_rfm_base.sql"))

    total_revenue = rfm["monetary"].sum()
    segments = (
        rfm.groupby("segment")
        .agg(
            customers=("customer_id", "count"),
            net_revenue=("monetary", "sum"),
            avg_revenue=("monetary", "mean"),
            avg_orders=("frequency", "mean"),
            avg_recency_days=("recency_days", "mean"),
        )
        .reset_index()
    )
    segments["customer_pct"] = 100 * segments["customers"] / segments["customers"].sum()
    segments["revenue_pct"] = 100 * segments["net_revenue"] / total_revenue
    segments["revenue_per_customer"] = segments["net_revenue"] / segments["customers"]
    segments["is_at_risk"] = segments["segment"].isin(AT_RISK_SEGMENTS)
    segments = segments.sort_values("net_revenue", ascending=False).round(2)

    print("\n--- RFM segments ---")
    print(segments[[
        "segment", "customers", "customer_pct", "net_revenue", "revenue_pct",
        "revenue_per_customer", "avg_recency_days",
    ]].to_string(index=False))

    at_risk = segments[segments["is_at_risk"]]
    print(f"\nRevenue at risk (segments that have gone quiet): "
          f"GBP {at_risk['net_revenue'].sum():,.2f} "
          f"({at_risk['revenue_pct'].sum():.1f}% of net revenue) "
          f"across {at_risk['customers'].sum():,} customers")

    champions = segments[segments["segment"] == "Champions"]
    if not champions.empty:
        c = champions.iloc[0]
        print(f"Champions: {c.customers:,.0f} customers ({c.customer_pct:.1f}%) "
              f"-> GBP {c.net_revenue:,.2f} ({c.revenue_pct:.1f}% of net revenue), "
              f"GBP {c.revenue_per_customer:,.0f} each")

    # ---- R x F grid for the heatmap -------------------------------------------
    heatmap = (
        rfm.groupby(["r_score", "f_score"])
        .agg(customers=("customer_id", "count"), net_revenue=("monetary", "sum"))
        .reset_index()
        .round(2)
    )

    # ---- Write ----------------------------------------------------------------
    outputs = {
        "q1_headline_kpis.csv": kpis,
        "q1_monthly_revenue.csv": monthly,
        "q1_revenue_concentration.csv": curve,
        "q1_concentration_checkpoints.csv": checkpoints,
        "q1_customer_rfm.csv": rfm,
        "q1_segment_summary.csv": segments,
        "q1_rfm_heatmap.csv": heatmap,
    }
    print()
    for name, frame in outputs.items():
        path = TABLES_DIR / name
        frame.to_csv(path, index=False)
        print(f"Wrote {path.relative_to(PROJECT_ROOT)}  ({len(frame):,} rows)")

    conn.close()


if __name__ == "__main__":
    main()
