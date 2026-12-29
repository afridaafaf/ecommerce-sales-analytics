"""
Step 5 - Render the static figures used in the README.

Seven charts, each answering one part of the two business questions. The
interactive versions live in the published dashboard (src/06_build_dashboard.py);
these PNGs are the version that renders inline on GitHub.

Outputs (outputs/figures/)
    fig1_monthly_revenue.png        net revenue by month
    fig2_revenue_concentration.png  Pareto curve of customer revenue
    fig3_rfm_segments.png           customers vs revenue by RFM segment
    fig4_rfm_heatmap.png            the Recency x Frequency grid
    fig5_returns_restated.png       what the GBP 723k returns figure is made of
    fig6_return_rate_by_country.png return rate by market vs the UK baseline
    fig7_product_family.png         every variant of the worst product family

Usage:
    python src/05_make_figures.py
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import viz_style as vs  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"


def load(name: str) -> pd.DataFrame:
    path = TABLES_DIR / name
    if not path.exists():
        print(f"Missing {path}. Run steps 3 and 4 first.", file=sys.stderr)
        raise SystemExit(1)
    return pd.read_csv(path)


# ---------------------------------------------------------------- figure 1
def fig_monthly_revenue() -> None:
    """Net revenue by month. One series, so no legend - the title names it."""
    d = load("q1_monthly_revenue.csv")
    x = pd.to_datetime(d["invoice_month"] + "-01")
    y = d["net_revenue"]

    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.plot(x, y, color=vs.SERIES[0], linewidth=2)
    ax.fill_between(x, y, color=vs.SERIES[0], alpha=0.10, linewidth=0)

    # Label only the peak and the final point - selective, not every month.
    peak = d["net_revenue"].idxmax()
    for idx, va, dy in ((peak, "bottom", 10), (len(d) - 1, "top", -14)):
        ax.plot(x[idx], y[idx], "o", color=vs.SERIES[0], markersize=7,
                markeredgecolor=vs.SURFACE, markeredgewidth=2, zorder=5)
        ax.annotate(
            vs.gbp(y[idx]),
            (x[idx], y[idx]), textcoords="offset points", xytext=(0, dy),
            ha="center", va=va, fontsize=9, fontweight="600", color=vs.INK,
        )

    mean = y.mean()
    ax.axhline(mean, color=vs.INK_SECONDARY, linewidth=1.5, dashes=(6, 4), zorder=1)
    ax.annotate(f"Monthly average  {vs.gbp(mean)}",
                (x.iloc[0], mean), textcoords="offset points", xytext=(2, 6),
                fontsize=8.5, color=vs.INK_SECONDARY)

    vs.titles(ax, "Net revenue by month",
              "December 2009 - December 2011. The final month is part-complete (to 9 Dec).")
    ax.set_ylim(0, y.max() * 1.18)
    ax.yaxis.set_major_formatter(lambda v, _: vs.gbp(v))
    vs.style_axes(ax)
    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig1_monthly_revenue.png", "net revenue by month")


# ---------------------------------------------------------------- figure 2
def fig_concentration() -> None:
    """Pareto curve: cumulative share of revenue against share of customers."""
    d = load("q1_revenue_concentration.csv")
    checkpoints = load("q1_concentration_checkpoints.csv")

    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.plot(d["customer_pct"], d["cumulative_revenue_pct"],
            color=vs.SERIES[0], linewidth=2)
    ax.fill_between(d["customer_pct"], d["cumulative_revenue_pct"],
                    color=vs.SERIES[0], alpha=0.10, linewidth=0)

    # An even distribution would be the 45-degree line - the gap is the story.
    ax.plot([0, 100], [0, 100], color=vs.AXIS, linewidth=1.5, dashes=(6, 4), zorder=1)
    ax.annotate("Even distribution", (62, 62), rotation=31, fontsize=8.5,
                color=vs.INK_SECONDARY, ha="center", va="bottom")

    for pct in (10, 20):
        row = checkpoints[checkpoints["top_customer_pct"] == pct].iloc[0]
        share = row["cumulative_revenue_pct"]
        ax.plot([pct, pct], [0, share], color=vs.INK_SECONDARY, linewidth=1, alpha=0.5, zorder=1)
        ax.plot(pct, share, "o", color=vs.SERIES[0], markersize=7,
                markeredgecolor=vs.SURFACE, markeredgewidth=2, zorder=5)
        ax.annotate(f"Top {pct}% of customers\n{share:.0f}% of revenue",
                    (pct, share), textcoords="offset points", xytext=(12, -4),
                    fontsize=9, color=vs.INK, fontweight="600", va="top")

    vs.titles(ax, "Revenue is concentrated in a small group of customers",
              "Cumulative share of net revenue, customers ranked highest to lowest.")
    ax.set_xlabel("Share of customers")
    ax.set_ylabel("Share of net revenue")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    vs.style_axes(ax)
    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig2_revenue_concentration.png", "Pareto curve")


# ---------------------------------------------------------------- figure 3
def fig_segments() -> None:
    """
    Customers vs revenue by segment. Two series, both percentages of their own
    total, so they share one axis honestly and a legend carries identity.
    """
    d = load("q1_segment_summary.csv").sort_values("revenue_pct", ascending=True)

    y = np.arange(len(d))
    height = 0.38
    fig, ax = plt.subplots(figsize=(10, 6))

    b1 = ax.barh(y + height / 2, d["revenue_pct"], height=height,
                 color=vs.SERIES[0], label="Share of net revenue", zorder=3)
    b2 = ax.barh(y - height / 2, d["customer_pct"], height=height,
                 color=vs.SERIES[1], label="Share of customers", zorder=3)
    vs.round_barh(ax, b1)
    vs.round_barh(ax, b2)

    for bars in (b1, b2):
        for bar in bars:
            width = bar.get_width()
            ax.annotate(f"{width:.1f}%",
                        (width, bar.get_y() + bar.get_height() / 2),
                        textcoords="offset points", xytext=(6, 0),
                        va="center", fontsize=8.5, color=vs.INK_SECONDARY)

    ax.set_yticks(y)
    ax.set_yticklabels(d["segment"], fontsize=9.5, color=vs.INK)
    vs.titles(ax, "A sixth of customers bring in over half the revenue",
              "RFM segments, ranked by revenue share. Based on the 5,838 customers "
              "who can be identified.")
    ax.set_xlim(0, max(d["revenue_pct"].max(), d["customer_pct"].max()) * 1.16)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    vs.style_axes(ax, xgrid=True, ygrid=False)
    ax.legend(handles=vs.legend_handles([
        ("Share of net revenue", vs.SERIES[0]),
        ("Share of customers", vs.SERIES[1]),
    ]), loc="lower right", ncol=1)
    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig3_rfm_segments.png", "segment sizes")


# ---------------------------------------------------------------- figure 4
def fig_rfm_heatmap() -> None:
    """R x F grid. Sequential encoding: one hue, light -> dark, plus cell labels."""
    d = load("q1_rfm_heatmap.csv")
    grid = d.pivot(index="r_score", columns="f_score", values="customers").fillna(0)
    grid = grid.sort_index(ascending=False)

    cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("blues", vs.BLUE_RAMP)

    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    im = ax.imshow(grid.values, cmap=cmap, aspect="auto")

    # Every cell carries its number, so the colour never has to be decoded alone.
    threshold = grid.values.max() * 0.55
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            v = grid.values[i, j]
            ax.text(j, i, f"{int(v):,}", ha="center", va="center", fontsize=9.5,
                    color=vs.SURFACE if v > threshold else vs.INK, fontweight="600")

    ax.set_xticks(range(grid.shape[1]))
    ax.set_xticklabels(grid.columns, fontsize=9.5)
    ax.set_yticks(range(grid.shape[0]))
    ax.set_yticklabels(grid.index, fontsize=9.5)
    ax.set_xlabel("Frequency score  (1 = fewest orders, 5 = most)")
    ax.set_ylabel("Recency score  (5 = bought most recently)")
    vs.titles(ax, "Where the customer base sits on recency and frequency",
              "Number of customers in each cell of the RFM grid.")

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    ax.set_xticks(np.arange(-0.5, grid.shape[1], 1), minor=True)
    ax.set_yticks(np.arange(-0.5, grid.shape[0], 1), minor=True)
    ax.grid(which="minor", color=vs.SURFACE, linewidth=2)
    ax.grid(which="major", visible=False)

    cbar = fig.colorbar(im, ax=ax, shrink=0.78, pad=0.03)
    cbar.set_label("Customers", color=vs.INK_SECONDARY, fontsize=9)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(length=0, labelsize=8.5, colors=vs.INK_SECONDARY)

    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig4_rfm_heatmap.png", "R x F grid")


# ---------------------------------------------------------------- figure 5
def fig_returns_restated() -> None:
    """
    What the returns figure is actually made of: one whole split into parts,
    drawn as a segmented bar with no baseline.
    """
    s = load("q2_returns_summary.csv").iloc[0]
    reversed_v = s["reversed_value"]
    genuine_v = s["genuine_returned_value"]
    total = reversed_v + genuine_v

    fig, ax = plt.subplots(figsize=(10, 2.9))

    parts = [
        ("Order-entry reversals", reversed_v, vs.SERIES[1]),
        ("Genuine customer returns", genuine_v, vs.SERIES[0]),
    ]
    left = 0.0
    gap = total * 0.004
    for label, value, colour in parts:
        ax.barh(0, value - gap, left=left, height=0.5, color=colour, zorder=3)
        ax.annotate(f"{vs.gbp(value)}   {100 * value / total:.0f}%",
                    (left + value / 2, 0), ha="center", va="center",
                    fontsize=10.5, fontweight="600", color=vs.SURFACE, zorder=4)
        left += value

    ax.set_xlim(0, total)
    ax.set_ylim(-0.75, 0.75)
    ax.axis("off")
    ax.set_title(f"Half of the {vs.gbp(total)} 'returns' figure is not a return at all", pad=40)
    ax.text(0, 1.14,
            "A cancellation matching a sale on customer, product and exact quantity "
            "within 24 hours is a keying\ncorrection, not a customer sending goods back.",
            transform=ax.transAxes, fontsize=9, color=vs.INK_SECONDARY, va="bottom")

    ax.legend(handles=vs.legend_handles([(p[0], p[2]) for p in parts]),
              loc="lower left", bbox_to_anchor=(0, -0.18), ncol=2)

    ax.annotate(
        f"Headline return rate {s['headline_return_rate_pct']:.2f}%"
        f"   restated to   {s['restated_return_rate_pct']:.2f}%",
        (0, -0.52), fontsize=10, fontweight="600", color=vs.INK, va="center",
    )

    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig5_returns_restated.png", "returns composition")


# ---------------------------------------------------------------- figure 6
def fig_country_returns() -> None:
    """Return rate by market, against the UK baseline as a reference line."""
    d = load("q2_returns_by_country.csv")
    d = d[d["gross_revenue"] >= 25_000].nlargest(12, "return_rate_pct")
    d = d.sort_values("return_rate_pct")
    uk = load("q2_returns_by_country.csv")
    uk_rate = float(uk.loc[uk["country"] == "United Kingdom", "return_rate_pct"].iloc[0])

    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.barh(d["country"], d["return_rate_pct"], height=0.55,
                   color=vs.SERIES[0], zorder=3)
    vs.round_barh(ax, bars)

    for bar, value in zip(bars, d["return_rate_pct"]):
        ax.annotate(f"{value:.1f}%", (value, bar.get_y() + bar.get_height() / 2),
                    textcoords="offset points", xytext=(7, 0), va="center",
                    fontsize=9, color=vs.INK_SECONDARY)

    ax.axvline(uk_rate, color=vs.INK_SECONDARY, linewidth=1.5, dashes=(6, 4), zorder=4)
    # Anchor the reference-line label in axes fraction on y so it cannot be
    # clipped above the topmost bar.
    ax.annotate(f"UK baseline  {uk_rate:.1f}%", (uk_rate, 0.99),
                xycoords=("data", "axes fraction"),
                textcoords="offset points", xytext=(6, -2), fontsize=8.5,
                color=vs.INK_SECONDARY, va="top", ha="left")

    vs.titles(ax, "Spain returns three and a half times as much as the UK",
              "Return rate by value, markets with at least £25,000 of gross trade.")
    ax.set_xlabel("Returned value as a share of gross revenue")
    ax.set_xlim(0, d["return_rate_pct"].max() * 1.17)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.tick_params(axis="y", labelsize=9.5, labelcolor=vs.INK)
    vs.style_axes(ax, xgrid=True, ygrid=False)
    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig6_return_rate_by_country.png", "return rate by market")


# ---------------------------------------------------------------- figure 7
def fig_product_family() -> None:
    """Every variant of the worst-performing product family, against baseline."""
    d = load("q2_worst_family_variants.csv").sort_values("return_rate_pct")
    s = load("q2_returns_summary.csv").iloc[0]
    baseline = s["headline_return_rate_pct"]

    labels = (
        d["description"].str.title().str.replace(r"\s+", " ", regex=True)
        + "  (" + d["stock_code"] + ")"
    )

    fig, ax = plt.subplots(figsize=(10, 4.4))
    bars = ax.barh(labels, d["return_rate_pct"], height=0.52,
                   color=vs.SERIES[0], zorder=3)
    vs.round_barh(ax, bars)

    for bar, value, gross in zip(bars, d["return_rate_pct"], d["gross_revenue"]):
        ax.annotate(f"{value:.0f}%", (value, bar.get_y() + bar.get_height() / 2),
                    textcoords="offset points", xytext=(7, 0), va="center",
                    fontsize=9, color=vs.INK_SECONDARY)

    ax.axvline(baseline, color=vs.INK_SECONDARY, linewidth=1.5, dashes=(6, 4), zorder=4)
    ax.annotate(f"Company baseline  {baseline:.1f}%", (baseline, 0.99),
                xycoords=("data", "axes fraction"),
                textcoords="offset points", xytext=(6, -2), fontsize=8.5,
                color=vs.INK_SECONDARY, va="top", ha="left")

    vs.titles(ax, "Every colourway of one product line comes back",
              "Return rate by value for each variant of stock-code family 79323. A single bad\n"
              "colour would be a merchandising miss; all seven points at the product itself.")
    ax.set_xlabel("Returned value as a share of gross revenue")
    ax.set_xlim(0, 108)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.tick_params(axis="y", labelsize=9.5, labelcolor=vs.INK)
    vs.style_axes(ax, xgrid=True, ygrid=False)
    fig.tight_layout()
    vs.save(fig, FIG_DIR / "fig7_product_family.png", "worst product family")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    vs.apply_style()
    print("Rendering figures:")
    fig_monthly_revenue()
    fig_concentration()
    fig_segments()
    fig_rfm_heatmap()
    fig_returns_restated()
    fig_country_returns()
    fig_product_family()
    print(f"\n7 figures written to {FIG_DIR.relative_to(PROJECT_ROOT)}/")


if __name__ == "__main__":
    main()
