"""
Step 7 - Export a formatted Excel workbook.

Packages the findings into one .xlsx so the analysis can be opened and filtered
by someone who does not run Python. Written with openpyxl, so no copy of Excel
is needed to produce it.

Sheets:
    Summary          headline KPIs and the answer to each business question
    Q1 Segments      RFM segment sizes, revenue and revenue at risk
    Q1 Concentration the Pareto checkpoints
    Q1 Customers     every scored customer (5,838 rows), filterable
    Q2 Returns       headline vs restated return rate
    Q2 Products      per-SKU return rates
    Q2 Markets       per-market return rates
    Q2 Reversals     every detected order-entry reversal
    Monthly          the monthly trend table

Usage:
    python src/07_export_excel.py
"""

from pathlib import Path
import sys

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
OUT_PATH = PROJECT_ROOT / "outputs" / "ecommerce_analysis.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10.5)
TITLE_FONT = Font(bold=True, size=13, color="1F3A5F")
LABEL_FONT = Font(bold=True, size=10.5)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(bottom=THIN)

MONEY = '£#,##0.00'
MONEY0 = '£#,##0'
PCT = '0.00"%"'
INT = '#,##0'

# Column name -> number format. Anything unlisted is left as text/general.
FORMATS = {
    "net_revenue": MONEY0, "gross_revenue": MONEY0, "returned_value": MONEY0,
    "cumulative_revenue": MONEY0, "monetary": MONEY, "avg_revenue": MONEY,
    "revenue_per_customer": MONEY, "genuine_returned_value": MONEY0,
    "reversed_value": MONEY, "gross_spend": MONEY, "avg_order_value": MONEY,
    "customer_pct": PCT, "revenue_pct": PCT, "return_rate_pct": PCT,
    "cumulative_revenue_pct": PCT, "genuine_return_rate_pct": PCT,
    "share_of_returned_value_pct": PCT, "headline_return_rate_pct": PCT,
    "restated_return_rate_pct": PCT, "reversed_share_of_returns_pct": PCT,
    "customers": INT, "orders": INT, "frequency": INT, "quantity": INT,
    "units_sold": INT, "recency_days": INT, "return_orders": INT, "variants": INT,
}


def load(name: str) -> pd.DataFrame:
    path = TABLES_DIR / name
    if not path.exists():
        print(f"Missing {path}. Run steps 3 and 4 first.", file=sys.stderr)
        raise SystemExit(1)
    return pd.read_csv(path)


def write_sheet(writer, df: pd.DataFrame, sheet: str, freeze: str = "A2") -> None:
    """Write a dataframe and style it: header band, filters, widths, formats."""
    df.to_excel(writer, sheet_name=sheet, index=False)
    ws = writer.sheets[sheet]

    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30

    for idx, col in enumerate(df.columns, start=1):
        letter = get_column_letter(idx)
        longest = max([len(str(col))] + [len(str(v)) for v in df[col].head(300)])
        ws.column_dimensions[letter].width = min(max(longest + 3, 11), 42)
        fmt = FORMATS.get(col)
        if fmt:
            for row in range(2, len(df) + 2):
                ws.cell(row=row, column=idx).number_format = fmt

    ws.freeze_panes = freeze
    ws.auto_filter.ref = ws.dimensions


def build_summary(writer) -> None:
    """A plain-language front sheet: the two questions and their answers."""
    kpis = load("q1_headline_kpis.csv").iloc[0]
    segments = load("q1_segment_summary.csv")
    returns = load("q2_returns_summary.csv").iloc[0]
    checkpoints = load("q1_concentration_checkpoints.csv").set_index("top_customer_pct")
    at_risk = segments[segments["is_at_risk"]]
    champions = segments[segments["segment"] == "Champions"].iloc[0]

    rows = [
        ("UK E-COMMERCE ANALYTICS", ""),
        ("Source", "Online Retail II, UCI Machine Learning Repository (ID 502)"),
        ("Period", f"{kpis.first_date[:10]} to {kpis.last_date[:10]}"),
        ("Transaction lines analysed", 1_043_052),
        ("", ""),
        ("HEADLINE FIGURES", ""),
        ("Net revenue", kpis.net_revenue),
        ("Gross revenue", kpis.gross_revenue),
        ("Orders", int(kpis.orders)),
        ("Identifiable customers", int(kpis.customers)),
        ("Products", int(kpis.products)),
        ("Markets", int(kpis.countries)),
        ("Average order value", kpis.avg_order_value),
        ("", ""),
        ("BUSINESS QUESTION 1", "Which customers drive revenue, and where should retention spend go?"),
        ("Top 1% of customers", f"{checkpoints.loc[1, 'cumulative_revenue_pct']:.1f}% of net revenue"),
        ("Top 10% of customers", f"{checkpoints.loc[10, 'cumulative_revenue_pct']:.1f}% of net revenue"),
        ("Top 20% of customers", f"{checkpoints.loc[20, 'cumulative_revenue_pct']:.1f}% of net revenue"),
        ("Champions", f"{int(champions.customers):,} customers ({champions.customer_pct:.1f}%) "
                      f"= {champions.revenue_pct:.1f}% of revenue, £{champions.revenue_per_customer:,.0f} each"),
        ("Revenue at risk", at_risk["net_revenue"].sum()),
        ("Customers at risk", int(at_risk["customers"].sum())),
        ("Answer", "Revenue is highly concentrated. Protect the 844 Champions first; put named "
                   "account management on the 74 'Cannot Lose Them' accounts worth £6,641 each."),
        ("", ""),
        ("BUSINESS QUESTION 2", "Is the £723K returns figure real, and where should operations intervene?"),
        ("Returned value (headline)", returns.returned_value),
        ("Headline return rate", f"{returns.headline_return_rate_pct:.2f}%"),
        ("Order-entry reversals", returns.reversed_value),
        ("Reversals as share of returns", f"{returns.reversed_share_of_returns_pct:.1f}%"),
        ("Genuine returned value", returns.genuine_returned_value),
        ("Restated return rate", f"{returns.restated_return_rate_pct:.2f}%"),
        ("Answer", "Roughly half the figure is order-entry reversal, not returns. Restated, the rate "
                   "is 1.87%. The real problem is concentrated: product family 79323 returns 36% "
                   "across all seven colourways, and Spain returns at 3.5x the UK rate."),
    ]

    df = pd.DataFrame(rows, columns=["Metric", "Value"])
    df.to_excel(writer, sheet_name="Summary", index=False, header=False)
    ws = writer.sheets["Summary"]
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 96

    for i, (label, value) in enumerate(rows, start=1):
        a, b = ws.cell(row=i, column=1), ws.cell(row=i, column=2)
        if label and not value and label.isupper():
            a.font = TITLE_FONT
        elif label:
            a.font = LABEL_FONT
            a.border = BORDER
            b.border = BORDER
        if isinstance(value, float):
            b.number_format = MONEY
        elif isinstance(value, int):
            b.number_format = INT
        b.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(OUT_PATH, engine="openpyxl") as writer:
        build_summary(writer)

        sheets = [
            ("q1_segment_summary.csv", "Q1 Segments"),
            ("q1_concentration_checkpoints.csv", "Q1 Concentration"),
            ("q1_customer_rfm.csv", "Q1 Customers"),
            ("q2_returns_summary.csv", "Q2 Returns"),
            ("q2_returns_by_product.csv", "Q2 Products"),
            ("q2_returns_by_country.csv", "Q2 Markets"),
            ("q2_chronic_products.csv", "Q2 Chronic SKUs"),
            ("q2_order_entry_reversals.csv", "Q2 Reversals"),
            ("q1_monthly_revenue.csv", "Monthly"),
        ]
        for filename, sheet in sheets:
            df = load(filename)
            write_sheet(writer, df, sheet)
            print(f"  {sheet:<20}{len(df):>8,} rows")

    print(f"\nWrote {OUT_PATH.relative_to(PROJECT_ROOT)} "
          f"({OUT_PATH.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
