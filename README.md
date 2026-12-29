# UK E-commerce Analytics — Customer Value and Returns

Analysis of **1,043,052 transaction lines** from a UK online gift retailer (December 2009 – December 2011), answering two business questions with Python and SQL.

**[View the interactive dashboard →](https://afridaafaf.github.io/ecommerce-sales-analytics/)**

![Revenue concentration](outputs/figures/fig2_revenue_concentration.png)

---

## The two questions

### 1. Marketing budget is flat next year. Which customers actually drive the revenue, and where should the retention spend go?

Revenue is far more concentrated than the customer count suggests.

| | |
|---|---|
| Top 1% of customers (58 accounts) | **31.1%** of net revenue |
| Top 10% of customers (583 accounts) | **63.3%** of net revenue |
| Top 20% of customers | **76.8%** of net revenue |
| *Champions* segment — 844 customers, 14.5% of the base | **52.9%** of net revenue, £10,442 each |
| Revenue sitting with customers who have gone quiet | **£2.31M** across 2,725 customers |

The highest-value retention target is not the largest group. **74 *Cannot Lose Them* customers are worth £6,641 each and have not ordered in roughly 11 months** — at that size it is a set of phone calls, not a campaign.

**Recommendations**

1. **Protect the 844 Champions before chasing new customers.** They carry 53% of revenue; a one-point retention improvement beats a 10% acquisition lift. *(£8.81M exposed.)*
2. **Put a named account manager on the 74 "Cannot Lose Them" accounts.** *(£491K at stake.)*
3. **Win back *At Risk* with a time-boxed offer; let most *Hibernating* go.** At Risk is £941K across 766 customers (£1,229 each); Hibernating is £658K across 1,495 (£440 each). The first is worth discounting for, the second mostly is not.
4. **Fix customer identification at checkout.** 22.5% of lines carry no customer ID, so £2.66M of revenue is invisible to every segmentation above.

![RFM segments](outputs/figures/fig3_rfm_segments.png)

---

### 2. Finance reports £723K lost to returns. Is that figure real, and where should operations intervene?

**Roughly half of it is not a return.**

£355.8K (49.2%) is *rapid order-entry reversal* — a cancellation matching a sale on customer, product and exact quantity within 24 hours. That is a keying correction, not a customer sending goods back: a real return involves picking, shipping and a change of mind, and does not come back the same hour with the quantity matching to the unit.

Two mistyped bulk orders alone account for **£245.7K — 34% of the entire returns figure**:

| Original | Reversal | Product | Units | Value | Reversed after |
|---|---|---|---|---|---|
| 581483 | C581484 | PAPER CRAFT, LITTLE BIRDIE | 80,995 | £168,470 | 12 minutes |
| 541431 | C541433 | MEDIUM CERAMIC TOP STORAGE JAR | 74,215 | £77,184 | 16 minutes |

**Restating on that basis takes the return rate from 3.61% to 1.87%.**

![What the returns figure is made of](outputs/figures/fig5_returns_restated.png)

What remains is concentrated rather than company-wide:

- **One product family is faulty.** Stock-code family 79323 (cherry lights) returns **36.4%** of everything it sells — 10× the company baseline. Every one of its seven colourways returns between 29% and 99%. A single bad colour would be a merchandising miss; all seven points at the product itself.
- **Spain returns at 3.5× the UK rate** — 13.1% against 3.7%, on £98.6K of trade. France (5.6%) and Denmark (5.9%) warrant the same look.
- **29 SKUs carry 18.6% of genuine returns**, and the worst 100 carry 64%. That is a reviewable list, not a company-wide programme.

**Recommendations**

1. **Stop reporting reversals as returns.** Together they overstate the problem by ~2× and send operations after a warehouse issue that is really a keyboard issue.
2. **Add a confirmation step for unusually large order lines.** A quantity threshold prompt would have caught both bulk errors. *(£245.7K of false returns prevented.)*
3. **Withdraw or re-source product family 79323.** *(~£17.9K a year, plus the warranty liability.)*
4. **Audit Spanish fulfilment.**
5. **Target the 29-SKU tail, not the whole catalogue.**

![Product family return rates](outputs/figures/fig7_product_family.png)

---

## Dataset

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) — UCI Machine Learning Repository (ID 502). Real invoice lines from a UK-registered online gift retailer, 01/12/2009 to 09/12/2011. Two worksheets, 1,067,371 raw rows.

The raw 46 MB workbook is **not** committed; `src/00_download_data.py` fetches it.

### Cleaning

| Stage | Rows | Removed |
|---|---|---|
| Raw rows loaded | 1,067,371 | |
| After dropping exact duplicates | 1,055,238 | 12,133 |
| After removing non-product service lines | 1,049,157 | 6,081 |
| After dropping non-positive prices | 1,043,052 | 6,105 |

Non-product lines are postage, bank charges, Amazon fees, carriage, samples and manual adjustments — recorded in the same table as merchandise but not trade. Non-positive prices are write-offs and bad-debt adjustments.

### Definitions

- **Net revenue** = `quantity × price`. Returns carry a negative quantity, so summing gives net revenue directly.
- **Return rate** is measured by **value**, not line count, because value is what reaches the margin.
- **Monetary** in RFM is net, so a customer is not credited for goods they sent back.

### Known limits

- 22.5% of lines have no customer ID, so segment shares are of *attributable* revenue (£16.66M), not the full £19.33M.
- December 2011 is part-complete (to the 9th) and dips for that reason, not a trading reason.
- The reversal rule requires an exact quantity match within 24 hours. A partial or slower correction is still counted as a genuine return, so **1.87% is a conservative restatement**.
- No cost data, so this is revenue analysis, not margin analysis.

---

## How it is built

```
.
├── run_all.py                  one-command pipeline
├── requirements.txt
├── src/
│   ├── 00_download_data.py     fetch the dataset from UCI
│   ├── 01_clean_data.py        clean, validate, cache as CSV
│   ├── 02_build_database.py    load into SQLite (indexes + views)
│   ├── 03_q1_customer_value.py business question 1: RFM + Pareto
│   ├── 04_q2_returns_leakage.py business question 2: returns + reversals
│   ├── 05_make_figures.py      seven static figures
│   ├── 06_build_dashboard.py   build docs/index.html
│   ├── 07_export_excel.py      formatted Excel workbook
│   ├── viz_style.py            shared palette and mark specs
│   └── dashboard_template.html dashboard markup, CSS and SVG chart layer
├── sql/                        every query, as readable .sql files
├── outputs/
│   ├── figures/                PNG charts
│   ├── tables/                 result tables as CSV
│   └── ecommerce_analysis.xlsx multi-sheet workbook
└── docs/index.html             the published dashboard
```

Aggregation is done in **SQL** (grouping, joins, window functions); **Python** handles orchestration, segmentation logic and charting. That split keeps the row-wise work in the engine built for it, and keeps every query reviewable as its own file in [`sql/`](sql/).

### Techniques used

- **RFM segmentation** — quintile scoring on recency, frequency and net monetary value, mapped onto ten standard segments via a regex grid.
- **Pareto / concentration analysis** — cumulative revenue share built with SQL window functions (`ROW_NUMBER`, running `SUM OVER`).
- **Anomaly separation** — a self-join with a time and quantity predicate to distinguish order-entry reversals from genuine returns.
- **Product-family roll-up** — stripping variant suffixes from stock codes to separate "one bad colour" from "a faulty product".
- **Data-quality reporting** — every cleaning stage logged with row counts, written to `data/processed/data_quality_report.csv`.

### Running it

```bash
pip install -r requirements.txt
python run_all.py
```

Steps 0–2 are slow (a ~46 MB download, then parsing a large workbook). To re-run only the analysis:

```bash
python run_all.py --from 3
```

Preview the dashboard locally:

```bash
python -m http.server -d docs 8000
```

### The dashboard

`docs/index.html` is a single self-contained file — no CDN, no charting library, no build step. Charts are rendered as hand-written SVG against a fixed set of mark specs (2px lines, bars capped at 24px with a 4px rounded data-end, hairline solid gridlines). Every chart has a hover readout and a table view beneath it, and the whole page has a validated light and dark palette.

---

## Other figures

![Net revenue by month](outputs/figures/fig1_monthly_revenue.png)
![RFM heatmap](outputs/figures/fig4_rfm_heatmap.png)
![Return rate by market](outputs/figures/fig6_return_rate_by_country.png)
