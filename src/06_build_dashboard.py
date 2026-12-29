"""
Step 6 - Build the published dashboard.

Reads the result tables written by steps 3 and 4, assembles them into a single
JSON payload, and injects that into src/dashboard_template.html to produce a
self-contained docs/index.html.

Self-contained is deliberate: no CDN, no charting library, no build step. The
page is one file that renders offline, loads instantly, and cannot break because
a third-party script moved. GitHub Pages serves docs/ directly.

Usage:
    python src/06_build_dashboard.py
"""

from pathlib import Path
import json
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
TEMPLATE_PATH = Path(__file__).resolve().parent / "dashboard_template.html"
OUT_PATH = PROJECT_ROOT / "docs" / "index.html"

TITLE = "UK E-commerce Analytics - Customer Value and Returns"
AUTHOR = "Afrida Afaf"
REPO_URL = "https://github.com/afridaafaf/ecommerce-sales-analytics"

# The Pareto curve has 5,838 points; this many is indistinguishable on screen
# and keeps the page small.
PARETO_POINTS = 260


def load(name: str) -> pd.DataFrame:
    path = TABLES_DIR / name
    if not path.exists():
        print(f"Missing {path}. Run steps 3 and 4 first.", file=sys.stderr)
        raise SystemExit(1)
    return pd.read_csv(path)


def build_payload() -> dict:
    kpis = load("q1_headline_kpis.csv").iloc[0]
    monthly = load("q1_monthly_revenue.csv")
    curve = load("q1_revenue_concentration.csv")
    checkpoints = load("q1_concentration_checkpoints.csv")
    segments = load("q1_segment_summary.csv")
    heat = load("q1_rfm_heatmap.csv")

    returns = load("q2_returns_summary.csv").iloc[0]
    returns_monthly = load("q2_returns_monthly.csv")
    countries = load("q2_returns_by_country.csv")
    family = load("q2_worst_family_variants.csv")
    concentration = load("q2_return_concentration.csv")

    # --- stat tiles -----------------------------------------------------------
    at_risk = segments[segments["is_at_risk"]]
    champions = segments[segments["segment"] == "Champions"].iloc[0]

    tiles = [
        {"label": "Net revenue", "value": f"£{kpis.net_revenue / 1e6:.2f}M",
         "note": "across 25 months", "noteStrong": f"{int(kpis.orders):,} orders"},
        {"label": "Customers", "value": f"{int(kpis.customers):,}",
         "note": "of revenue", "noteStrong": f"Top 10% → {checkpoints.set_index('top_customer_pct').loc[10, 'cumulative_revenue_pct']:.0f}%"},
        {"label": "Average order value", "value": f"£{kpis.avg_order_value:,.0f}",
         "note": f"across {int(kpis.products):,} products"},
        {"label": "Revenue at risk", "value": f"£{at_risk['net_revenue'].sum() / 1e6:.2f}M",
         "note": "who have gone quiet",
         "noteStrong": f"{int(at_risk['customers'].sum()):,} customers"},
        {"label": "Return rate", "value": f"{returns.restated_return_rate_pct:.2f}%",
         "note": "once order-entry reversals are removed",
         "noteStrong": f"was {returns.headline_return_rate_pct:.2f}%"},
    ]

    # --- Pareto downsample ----------------------------------------------------
    step = max(1, len(curve) // PARETO_POINTS)
    pareto = curve.iloc[::step].copy()
    if pareto.iloc[-1]["revenue_rank"] != curve.iloc[-1]["revenue_rank"]:
        pareto = pd.concat([pareto, curve.tail(1)])

    # --- markets: worst by rate, with the UK kept in for reference ------------
    traded = countries[countries["gross_revenue"] >= 25_000]
    top_markets = traded.nlargest(10, "return_rate_pct").sort_values(
        "return_rate_pct", ascending=False
    )
    uk_rate = float(countries.loc[countries["country"] == "United Kingdom",
                                  "return_rate_pct"].iloc[0])

    # --- product family variants ----------------------------------------------
    fam = family.sort_values("return_rate_pct", ascending=False).copy()
    fam["label"] = fam["description"].str.title().str.replace(r"\s+", " ", regex=True)

    return {
        "tiles": tiles,
        "monthly": [
            {"month": r.invoice_month, "gross": r.gross_revenue,
             "returned": r.returned_value, "net": r.net_revenue, "orders": int(r.orders)}
            for r in monthly.itertuples()
        ],
        "pareto": [
            {"cpct": round(r.customer_pct, 3), "rpct": round(r.cumulative_revenue_pct, 3)}
            for r in pareto.itertuples()
        ],
        "checkpoints": [
            {"pct": int(r.top_customer_pct), "customers": int(r.customers),
             "revenue": r.cumulative_revenue, "rpct": r.cumulative_revenue_pct}
            for r in checkpoints.itertuples()
        ],
        "segments": [
            {"segment": r.segment, "customers": int(r.customers),
             "customer_pct": r.customer_pct, "net_revenue": r.net_revenue,
             "revenue_pct": r.revenue_pct, "per_customer": r.revenue_per_customer,
             "avg_recency": r.avg_recency_days}
            for r in segments.sort_values("revenue_pct", ascending=False).itertuples()
        ],
        "heatmap": [
            {"r": int(r.r_score), "f": int(r.f_score),
             "customers": int(r.customers), "revenue": r.net_revenue}
            for r in heat.itertuples()
        ],
        "returns": {
            "gross": returns.gross_revenue,
            "total": returns.returned_value,
            "reversed": returns.reversed_value,
            "genuine": returns.genuine_returned_value,
            "reversal_lines": int(returns.reversal_lines),
            "headline_rate": returns.headline_return_rate_pct,
            "restated_rate": returns.restated_return_rate_pct,
        },
        "returns_monthly": [
            {"month": r.invoice_month, "gross": r.gross_revenue,
             "returned": r.returned_value, "rate": r.return_rate_pct}
            for r in returns_monthly.itertuples()
        ],
        "countries": [
            {"country": r.country, "orders": int(r.orders), "gross": r.gross_revenue,
             "returned": r.returned_value, "rate": r.return_rate_pct}
            for r in top_markets.itertuples()
        ],
        "uk_rate": uk_rate,
        "family": [
            {"label": r.label, "description": r.description, "stock_code": r.stock_code,
             "orders": int(r.orders), "gross": r.gross_revenue,
             "returned": r.returned_value, "rate": r.return_rate_pct}
            for r in fam.itertuples()
        ],
        "concentration": [
            {"n": int(r.top_n_skus), "share": r.share_of_returned_value_pct}
            for r in concentration.itertuples()
        ],
    }


def main() -> None:
    if not TEMPLATE_PATH.exists():
        print(f"Template not found at {TEMPLATE_PATH}", file=sys.stderr)
        raise SystemExit(1)

    payload = build_payload()
    html = TEMPLATE_PATH.read_text(encoding="utf-8")

    # json.dumps output is injected into a <script> block, so close any sequence
    # that would end the element early.
    data_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")

    html = (html
            .replace("__DATA__", data_json)
            .replace("__TITLE__", TITLE)
            .replace("__AUTHOR__", AUTHOR)
            .replace("__REPO_URL__", REPO_URL))

    for placeholder in ("__DATA__", "__TITLE__", "__AUTHOR__", "__REPO_URL__"):
        if placeholder in html:
            print(f"Placeholder {placeholder} was not replaced", file=sys.stderr)
            raise SystemExit(1)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(html, encoding="utf-8")

    print(f"Wrote {OUT_PATH.relative_to(PROJECT_ROOT)} "
          f"({OUT_PATH.stat().st_size / 1024:.0f} KB, self-contained)")
    print(f"  {len(payload['monthly'])} months, {len(payload['pareto'])} Pareto points, "
          f"{len(payload['segments'])} segments, {len(payload['countries'])} markets, "
          f"{len(payload['family'])} product variants")
    print(f"\nPreview locally:  python -m http.server -d docs 8000")


if __name__ == "__main__":
    main()
