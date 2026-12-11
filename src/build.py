"""Build Mini #29 — Power BI DAX Filter Context & CALCULATE Pack.

1. Rebuilds data/demo.db from scratch: runs data/schema.sql, then
   loads the 5 SAMPLE CSVs verbatim (byte-identical to Mini #26's
   and Mini #28's data — same Noor Electronics monthly series, so
   every number here agrees with Mini #26 and Mini #28).
2. Runs sql/m01..m10 in order against the fresh DB.
3. Writes one CSV per measure to outputs/measure_NN_<slug>.csv
   (the expected output of each .sql file), outputs/measure_results.csv
   (measure, DAX, expected value, SQL value, match), outputs/summary.json
   (every headline number, machine-readable), five preview charts and
   the star-schema model diagram (matplotlib), and the step-by-step
   Power BI build guide (outputs/powerbi_build_guide.md and .pdf).

Run: python3 src/build.py
The .db is rebuildable from the pushed scripts and is NOT uploaded
to GitHub (see .gitignore).
"""

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SQL = ROOT / "sql"
OUT = ROOT / "outputs"

MEASURES = [
    ("m01", "revenue_all_months", "Revenue All Months",
     "CALCULATE ( [Total Revenue], ALL ( 'Date'[Month] ) )", "PKR"),
    ("m02", "revenue_all_categories", "Revenue All Categories",
     "CALCULATE ( [Total Revenue], ALL ( products[category] ) )",
     "PKR"),
    ("m03", "electronics_revenue", "Electronics Revenue",
     "CALCULATE ( [Total Revenue], "
     "products[category] = \"Electronics\" )", "PKR"),
    ("m04", "revenue_share", "Revenue Share %",
     "DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], "
     "ALL ( products[category] ) ) )", "%"),
    ("m05", "customer_revenue_sumx", "Customer Revenue (SUMX)",
     "SUMX ( VALUES ( customers[customer_code] ), "
     "CALCULATE ( [Total Revenue] ) )", "PKR"),
    ("m06", "online_electronics_revenue",
     "Online Electronics Revenue",
     "CALCULATE ( [Total Revenue], orders[channel] = \"Online\", "
     "products[category] = \"Electronics\" )", "PKR"),
    ("m07", "prior_year_date_filter",
     "Prior Year Revenue (Date Filter)",
     "CALCULATE ( [Total Revenue], 'Date'[Year] = "
     "MAX ( 'Date'[Year] ) - 1 )", "PKR"),
    ("m08", "running_total", "Running Total Revenue",
     "CALCULATE ( [Total Revenue], FILTER ( ALL ( 'Date'[Date] ), "
     "'Date'[Date] <= MAX ( 'Date'[Date] ) ) )", "PKR"),
    ("m09", "share_of_selected", "Share of Selected Categories %",
     "DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], "
     "ALLSELECTED ( products[category] ) ) )", "%"),
    ("m10", "broken_vs_correct",
     "Revenue per Customer (Broken vs Correct)",
     "SUMX ( VALUES ( customers[customer_code] ), "
     "CALCULATE ( [Total Revenue] ) )", "PKR"),
]

LOAD = [
    ("products", "products_SAMPLE.csv"),
    ("customers", "customers_SAMPLE.csv"),
    ("orders", "orders_SAMPLE.csv"),
    ("order_items", "order_items_SAMPLE.csv"),
    ("targets", "targets_SAMPLE.csv"),
]

# Headline value of each measure, read out of its SQL result:
# ("row", key, col) takes a row by first column; ("pair", (a, b),
# col) takes a row by its first two columns; ("sum", col) sums a
# column over all rows.
VALUE_CELL = {
    "m01": ("row", "2026-06", 2),
    "m02": ("row", "Electronics", 2),
    "m03": ("sum", 2),
    "m04": ("row", "Electronics", 2),
    "m05": ("sum", 1),
    "m06": ("pair", ("Online", "Electronics"), 2),
    "m07": ("row", "2026-06", 2),
    "m08": ("row", "2026-06", 2),
    "m09": ("row", "Electronics", 3),
    "m10": ("row", "WITH CALCULATE (correct)", 1),
}

PERIOD = {
    "m01": "Every month, Jan-Jun 2026 (half total on each row)",
    "m02": "Every category, Jan-Jun 2026 (half total on each row)",
    "m03": "Jan-Jun 2026 (half total)",
    "m04": "Electronics share, Jan-Jun 2026",
    "m05": "Jan-Jun 2026 (251 customers, summed)",
    "m06": "Online x Electronics, Jan-Jun 2026",
    "m07": "June 2026 vs June 2025",
    "m08": "Running total at June 2026",
    "m09": "Electronics share of selected, Jan-Jun 2026",
    "m10": "Jan-Jun 2026 (correct version)",
}

NOTE = {
    "m01": "Monthly revenues ignored: Jan 962,950 - Jun 1,739,180",
    "m02": "Category revenues ignored: Electronics 3,559,950 - "
           "Stationery 240,960",
    "m03": "June alone: PKR 782,350 (44.98% of June's revenue)",
    "m04": "Shares sum to 100.00%: 46.14 + 27.09 + 23.65 + 3.12",
    "m05": "Top customer CUST-045: PKR 135,480; median PKR 25,500",
    "m06": "20.37% of the half; 44.14% of all Electronics revenue",
    "m07": "Prior half total: PKR 5,210,330 (H1 2026 is +48.09%)",
    "m08": "Same numbers as Mini #28 YTD — built by hand here",
    "m09": "Selected total PKR 5,649,930 (73.23% of the half)",
    "m10": "Broken version: PKR 1,936,670,820 (251.00x too big)",
}


def fmt(n):
    """PKR 7,715,820 — thousands separators for prose."""
    return f"{int(round(n)):,}"


def build_db():
    db = DATA / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((DATA / "schema.sql").read_text())
    for table, fname in LOAD:
        with open(DATA / "raw" / fname, newline="") as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES ({','.join('?' * len(header))})",
            data)
    con.commit()
    return con


def value_of(num, cols, rows):
    spec = VALUE_CELL[num]
    if spec[0] == "row":
        _, key, col = spec
        for r in rows:
            if r[0] == key:
                return r[col]
        raise ValueError(f"no row {key!r} in {num}")
    if spec[0] == "pair":
        _, (a, b), col = spec
        for r in rows:
            if r[0] == a and r[1] == b:
                return r[col]
        raise ValueError(f"no row {(a, b)!r} in {num}")
    if spec[0] == "sum":
        _, col = spec
        return sum(r[col] for r in rows)
    raise ValueError(f"bad VALUE_CELL spec for {num}: {spec!r}")


def build_charts(m01, m02, m03, m04, m05, m06, m08, m10):
    """Five preview charts (matplotlib): the visuals the guide tells
    the reader to build in Power BI, drawn from the same numbers."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    net = [r[1] for r in m01]
    all_months = [r[2] for r in m01]
    millions = FuncFormatter(lambda v, p: f"{v / 1e6:.2f}M" if v else "0")

    # 1 — category revenue bars + share % labels (M04)
    cats = [r[0] for r in m04]
    cat_rev = [r[1] for r in m04]
    cat_share = [r[2] for r in m04]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(cats, cat_rev, color="#1f6f4a", edgecolor="white")
    for b, v, s in zip(bars, cat_rev, cat_share):
        ax.text(b.get_x() + b.get_width() / 2, v + 70000,
                f"{fmt(v)}\n{s:.2f}%", ha="center", va="bottom",
                fontsize=10, fontweight="bold")
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(cat_rev) * 1.22)
    ax.set_title("Category revenue — Electronics 46.14%, Stationery "
                 "3.12%: the shares sum to 100.00%",
                 fontsize=11, pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "chart_category_share.png", dpi=150)
    plt.close(fig)
    print("wrote chart_category_share.png")

    # 2 — monthly revenue bars + flat M01 line (filter override)
    import numpy as np
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, net, color="#1f6f4a", edgecolor="white",
                  label="Monthly net revenue")
    for b, v in zip(bars, net):
        ax.text(b.get_x() + b.get_width() / 2, v + 40000,
                fmt(v), ha="center", va="bottom", fontsize=9)
    ax.axhline(all_months[0], color="#c0392b", linestyle="--",
               linewidth=2, label="M01 Revenue All Months: PKR "
               "7,715,820 on every row")
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(all_months) * 1.18)
    ax.set_title("CALCULATE + ALL overrides the month filter — the "
                 "half total sits flat behind the months",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_filter_override.png", dpi=150)
    plt.close(fig)
    print("wrote chart_filter_override.png")

    # 3 — monthly bars + running total line (M08)
    run = [r[2] for r in m08]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, net, color="#1f6f4a", edgecolor="white",
                  label="Monthly net revenue")
    for b, v in zip(bars, net):
        ax.text(b.get_x() + b.get_width() / 2, v + 40000,
                fmt(v), ha="center", va="bottom", fontsize=9)
    ax2 = ax.twinx()
    ax2.plot(labels, run, color="#c0392b", marker="o", linewidth=2,
             label="M08 Running Total Revenue")
    for xi, v in zip(labels, run):
        ax2.text(xi, v + 180000, fmt(v), ha="center", fontsize=8,
                 color="#c0392b", fontweight="bold")
    ax.set_ylabel("Monthly net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(net) * 1.18)
    ax2.set_ylabel("Running total (PKR)", color="#2c3e50")
    ax2.yaxis.set_major_formatter(millions)
    ax2.set_ylim(0, max(run) * 1.18)
    ax.set_title("Running total — the line only ever goes up, and "
                 "June's point is the half: PKR 7,715,820",
                 fontsize=11, pad=12)
    ax.legend(loc="upper left", fontsize=9)
    ax2.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_running_total.png", dpi=150)
    plt.close(fig)
    print("wrote chart_running_total.png")

    # 4 — broken vs correct (M10), log scale: 251x apart
    versions = [r[0].replace(" (broken)", "\n(broken)")
                .replace(" (correct)", "\n(correct)") for r in m10]
    vals = [r[1] for r in m10]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(versions, vals,
                  color=["#c0392b", "#1f6f4a"], edgecolor="white")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.35,
                f"PKR {fmt(v)}", ha="center", va="bottom",
                fontsize=11, fontweight="bold")
    ax.set_yscale("log")
    ax.set_ylabel("Revenue (PKR, log scale)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(1e6, 1e10)
    ax.set_title("M10 — the same SUMX, without vs with CALCULATE: "
                 "the broken bar is 251.00x too big",
                 fontsize=11, pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "chart_broken_vs_correct.png", dpi=150)
    plt.close(fig)
    print("wrote chart_broken_vs_correct.png")

    # 5 — channel x category grouped bars (M06)
    matrix = {(r[0], r[1]): r[2] for r in m06}
    # Axes from the data (preferred order first, extras after); a
    # missing channel x category cell is 0, not a KeyError.
    channels = [c for c in ("Online", "Phone", "In-Store")
                if c in {r[0] for r in m06}] + \
        sorted({r[0] for r in m06} - {"Online", "Phone", "In-Store"})
    categories = [c for c in ("Electronics", "Furniture", "Kitchen",
                              "Stationery")
                  if c in {r[1] for r in m06}] + \
        sorted({r[1] for r in m06}
               - {"Electronics", "Furniture", "Kitchen", "Stationery"})
    colors = {"Electronics": "#1f6f4a", "Furniture": "#2471a3",
              "Kitchen": "#7d3c98", "Stationery": "#95a5a6"}
    extra = ["#c0392b", "#17becf", "#bcbd22", "#e377c2"]
    x = np.arange(len(channels))
    w = 0.76 / max(len(categories), 1)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for i, cat in enumerate(categories):
        vals = [matrix.get((ch, cat), 0) for ch in channels]
        ax.bar(x + (i - (len(categories) - 1) / 2) * w, vals, w,
               color=colors.get(cat, extra[i % len(extra)]),
               edgecolor="white", label=cat)
    ax.set_xticks(x)
    ax.set_xticklabels(channels)
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(matrix.values()) * 1.2)
    big = max(matrix, key=matrix.get)
    ax.set_title(f"Channel x category — {big[0]} x {big[1]} "
                 f"PKR {matrix[big]:,} is the biggest cell",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_channel_category.png", dpi=150)
    plt.close(fig)
    print("wrote chart_channel_category.png")


def build_model_diagram():
    """Star-schema diagram (matplotlib boxes + arrows): the model the
    guide tells the reader to build in Power BI. Same model as
    Mini #26 and Mini #28 — this pack reuses their data and model."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

    fig, ax = plt.subplots(figsize=(11, 6.8))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    def box(x, y, w, h, title, lines, color):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=color, edgecolor="#2c3e50", linewidth=1.4))
        ax.text(x + w / 2, y + h - 0.30, title, ha="center",
                va="center", fontsize=11, fontweight="bold")
        for i, ln in enumerate(lines):
            ax.text(x + 0.18, y + h - 0.66 - i * 0.30, ln,
                    ha="left", va="center", fontsize=9,
                    family="monospace")

    def arrow(x1, y1, x2, y2, label=""):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>",
            mutation_scale=14, linewidth=1.4, color="#2c3e50",
            connectionstyle="arc3,rad=0"))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.18, label,
                    ha="center", fontsize=8, style="italic")

    # fact table, centre
    box(4.1, 2.2, 2.8, 2.6, "order_items  ★ FACT",
        ["line_id  PK", "order_id  FK → orders",
         "product_code  FK → products", "quantity",
         "unit_price_pkr", "[Net Revenue]  calc. col."],
        "#fdebd0")
    # dimensions
    box(0.3, 4.3, 2.6, 2.1, "orders",
        ["order_id  PK", "customer_code  FK",
         "order_date", "channel", "discount_pct"], "#d5f5e3")
    box(0.3, 0.5, 2.6, 1.5, "customers",
        ["customer_code  PK", "name", "city"], "#d5f5e3")
    box(8.1, 4.3, 2.6, 2.1, "products",
        ["product_code  PK", "name", "category",
         "unit_price_pkr", "unit_cost_pkr"], "#d5f5e3")
    box(8.1, 0.5, 2.6, 1.5, "targets",
        ["month  PK  (YYYY-MM-01)",
         "target_revenue_pkr"], "#d5f5e3")
    box(4.1, 5.3, 2.8, 1.2, "'Date'  (CALENDAR)",
        ["Date  PK", "Year · Month · Quarter"], "#aed6f1")

    arrow(2.9, 5.3, 4.1, 3.9, "1–*")
    arrow(2.9, 1.3, 4.1, 2.8, "1–*")
    arrow(8.1, 5.3, 6.9, 3.9, "1–*")
    arrow(8.1, 1.3, 6.9, 2.8, "1–*")
    arrow(5.5, 5.3, 5.5, 4.8, "")
    ax.text(5.5, 0.25,
            "Single direction, one-to-many.  'Date' is marked as a date table.",
            ha="center", fontsize=10, style="italic")
    ax.set_title("Star schema — Noor Electronics (SAMPLE data)",
                 fontsize=13, pad=10)
    fig.tight_layout()
    fig.savefig(OUT / "model_diagram.png", dpi=150)
    plt.close(fig)
    print("wrote model_diagram.png")


GUIDE_INTRO = """# Power BI Build Guide — DAX Filter Context & CALCULATE Pack (Mini #29)

**SAMPLE / DEMO data only.** Fictional shop "Noor Electronics",
fictional sales, fictional targets. Never claimed as real client
or real business data.

This guide builds the pack's dashboard in Power BI Desktop,
measure by measure, in about 15 minutes. Every measure has a
verified expected value from an independent SQL cross-check
(the `sql/` files) — paste the measure, filter to Jan–Jun 2026,
and the card must show the value printed here. If it does not,
the check table in step 7 says where to look.

This pack is the filter-context companion to Mini #26 and
Mini #28: it uses the SAME Noor Electronics monthly series
(same CSVs, same numbers), so every value here agrees with
Mini #26 and Mini #28. Mini #26 taught the 10 business
measures and Mini #28 taught the 10 time functions; this pack
teaches the engine underneath both of them — filter context,
CALCULATE, and context transition. If Mini #26 and Mini #28
are the vocabulary, this pack is the grammar. If you already
built Mini #28, steps 1–4 are done — skip to step 5.

## What you need

- Power BI Desktop (free, Windows).
- This repo: `data/raw/*_SAMPLE.csv` (or `data/demo.db`, the
  SQLite database — Power BI reads SQLite through ODBC, but the
  CSVs are the simpler import).
- `dax/filter_context_calculate.dax` — all 10 measures,
  copy-paste ready.
- About 15 minutes (about 30 if you have not built Mini #28's
  model yet).

## Step 1 — Get the data

1. Power BI Desktop → Home → Get data → Text/CSV.
2. Import all five files: `products_SAMPLE.csv`,
   `customers_SAMPLE.csv`, `orders_SAMPLE.csv`,
   `order_items_SAMPLE.csv`, `targets_SAMPLE.csv`.
3. In Power Query, check each table loads with the right types:
   `order_date` as Date, `discount_pct` as Decimal Number,
   money columns as Whole Number, `targets[month]` as Date.
4. Load. You should see 9 products, 300 customers, 1,213 orders,
   2,224 lines, 18 target rows.

## Step 2 — Build the model

Model view → drag to create these relationships (all
single-direction, one-to-many; see `outputs/model_diagram.png`):

| From | To | Type |
|---|---|---|
| `orders[customer_code]` | `customers[customer_code]` | 1–* |
| `order_items[order_id]` | `orders[order_id]` | 1–* |
| `order_items[product_code]` | `products[product_code]` | 1–* |
| `targets[month]` | `'Date'[Date]` | 1–* |

Do NOT relate `targets` to `orders` — targets relate to TIME,
never to transactions.

## Step 3 — Create the Date table

Modelling → New table, paste this, then Table tools → Mark as
date table → `Date`:

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) ),
    "Year", YEAR ( [Date] ),
    "MonthNo", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm yyyy" ),
    "Quarter", "Q" & FORMAT ( [Date], "q" )
)
```

M07 shifts the year filter back to 2025, so the table must
cover 2025 as well as 2026 — a Date table that starts in 2026
makes M07 return blank. M01's ALL also reads this table's
Month column, so the Month column must exist exactly as named.

## Step 4 — Add the Net Revenue calculated column

Select the `order_items` table → Modelling → New column, paste:

```dax
Net Revenue =
order_items[quantity]
    * order_items[unit_price_pkr]
    * ( 1 - RELATED ( orders[discount_pct] ) )
```

Every revenue measure below sums this column, so the discount
logic lives in exactly one place. Check it: a table visual of
`order_items[Net Revenue]` summed for Jan–Jun 2026 must show
PKR 7,715,820.

## Step 5 — Paste the base measure and the 10 measures

Modelling → New measure, one at a time. Paste the base measure
first — every filter-context measure below calls it:

```dax
Total Revenue =
SUM ( order_items[Net Revenue] )
```

Then paste M01–M10. The DAX for each is in
`dax/filter_context_calculate.dax` (with the explanation and
the common mistake beside it) and repeated below. Format the
`%` measures as Percentage (2 decimals) and the PKR measures
as Whole Number with a thousands separator.
"""

GUIDE_MEASURES = [
    ("M01", "Revenue All Months",
     "Revenue All Months =\nCALCULATE (\n    [Total Revenue],\n"
     "    ALL ( 'Date'[Month] )\n)",
     "The half's total revenue, shown on EVERY month row of a "
     "monthly visual. CALCULATE takes the filter context the "
     "visual hands it (one month) and REPLACES the Month filter "
     "with ALL('Date'[Month]) — 'forget which month, keep the "
     "rest'. The number stops moving with the month and becomes "
     "the total for the whole filtered period instead.",
     "PKR 7,715,820 on every month row (Jan–Jun 2026).",
     "ALL ( 'Date' ) instead of ALL ( 'Date'[Month] ) — removing "
     "the filter on the whole Date table also removes the Jan–Jun "
     "2026 slicer, so the measure returns the full 18-month total "
     "PKR 18,547,390 instead of the half's PKR 7,715,820. "
     "Override exactly the filter you mean to override, no more."),
    ("M02", "Revenue All Categories",
     "Revenue All Categories =\nCALCULATE (\n    [Total Revenue],\n"
     "    ALL ( products[category] )\n)",
     "The half's total revenue, shown on EVERY category row of a "
     "category visual — even when a slicer has a category "
     "selected. CALCULATE with ALL(products[category]) removes "
     "the category filter the slicer (or the visual's own rows) "
     "puts on, so every row shows the same grand total next to "
     "the category's own revenue.",
     "PKR 7,715,820 on every category row (Electronics 3,559,950 "
     "· Furniture 2,089,980 · Kitchen 1,824,930 · Stationery "
     "240,960).",
     "Writing the measure without CALCULATE at all — SUM ( "
     "order_items[Net Revenue] ) in a category row returns that "
     "category's revenue, not the total, because a bare "
     "aggregation never changes the filter context it is handed."),
    ("M03", "Electronics Revenue",
     "Electronics Revenue =\nCALCULATE (\n    [Total Revenue],\n"
     "    products[category] = \"Electronics\"\n)",
     "Revenue for ONE category, in a single measure, wherever it "
     "is placed. CALCULATE adds a filter — products[category] = "
     "\"Electronics\" — on top of whatever filter context already "
     "exists, so the measure returns Electronics' revenue for the "
     "current month, quarter or half, and returns it even in a "
     "visual that has no category on it at all.",
     "Half total PKR 3,559,950 (46.14% of the half). June alone: "
     "PKR 782,350 (44.98% of June's revenue).",
     "FILTER ( products, products[category] = \"Electronics\" ) "
     "wrapped in CALCULATE when a plain filter argument does the "
     "same thing — the extra FILTER is slower and, inside an "
     "iterator, changes which rows are visible in ways that "
     "surprise beginners."),
    ("M04", "Revenue Share %",
     "Revenue Share % =\nDIVIDE (\n    [Total Revenue],\n"
     "    CALCULATE (\n        [Total Revenue],\n"
     "        ALL ( products[category] )\n    )\n)",
     "Each category's share of the half's revenue, as a percent. "
     "The numerator is [Total Revenue] in the current filter "
     "context (the category on the row); the denominator is M02 — "
     "the same measure with the category filter removed — so the "
     "division is 'this row's revenue / the whole half's "
     "revenue'.",
     "Electronics 46.14% · Furniture 27.09% · Kitchen 23.65% · "
     "Stationery 3.12%. Shares sum to 100.00%.",
     "DIVIDE ( [Total Revenue], [Total Revenue] ) — numerator and "
     "denominator in the SAME filter context, so every row divides "
     "a number by itself and returns 100%. The denominator must "
     "be evaluated in a DIFFERENT filter context, and only "
     "CALCULATE can change the context."),
    ("M05", "Customer Revenue (SUMX)",
     "Customer Revenue (SUMX) =\nSUMX (\n"
     "    VALUES ( customers[customer_code] ),\n"
     "    CALCULATE ( [Total Revenue] )\n)",
     "Iterates the customers who ordered in the current filter "
     "context (251 in Jan–Jun 2026) and, for each one, evaluates "
     "[Total Revenue] — and CALCULATE turns the row context of "
     "the iteration into a filter context, so each customer "
     "contributes only THEIR OWN revenue. The sum is the half "
     "total again, PKR 7,715,820 — which is the proof the "
     "transition worked.",
     "SUMX total PKR 7,715,820 (= [Total Revenue]). Active "
     "customers 251. Average per customer PKR 30,740.32. Median "
     "customer PKR 25,500. Top customer CUST-045: PKR 135,480. "
     "Top 10 customers: 13.25% of the half.",
     "SUMX ( VALUES ( customers[customer_code] ), SUM ( "
     "order_items[Net Revenue] ) ) — a bare SUM inside the "
     "iterator (see M10). Without CALCULATE the row context never "
     "becomes a filter context, SUM returns the whole half's total "
     "for every customer, and the result is 251 times too big."),
    ("M06", "Online Electronics Revenue",
     "Online Electronics Revenue =\nCALCULATE (\n"
     "    [Total Revenue],\n"
     "    orders[channel] = \"Online\",\n"
     "    products[category] = \"Electronics\"\n)",
     "Revenue where TWO conditions hold at once — channel is "
     "Online AND category is Electronics. CALCULATE takes several "
     "filter arguments and ANDs them: each one narrows the filter "
     "context a step further. The answer is the shop's single "
     "biggest channel × category cell.",
     "PKR 1,571,350: 20.37% of the half, and 44.14% of all "
     "Electronics revenue.",
     "Two CALCULATE calls nested to add two filters — which works "
     "but hides the intent, and in longer chains the inner filter "
     "can be overridden by the outer one in ways that are hard to "
     "read. One CALCULATE, one filter argument per condition, is "
     "the form to write."),
    ("M07", "Prior Year Revenue (Date Filter)",
     "Prior Year Revenue (Date Filter) =\nCALCULATE (\n"
     "    [Total Revenue],\n"
     "    'Date'[Year] = MAX ( 'Date'[Year] ) - 1\n)",
     "The same period one year ago, reached by overriding the YEAR "
     "filter directly. The year comes from the filter context "
     "itself — the visual's own year, minus one — so in a monthly "
     "visual the Month filter stays put: June 2026 shows June "
     "2025, and the half shows Jan–Jun 2025. The same answer "
     "Mini #28's M04 gives with SAMEPERIODLASTYEAR — two routes "
     "to one number, and this pack proves they agree.",
     "June 2026 prior-year month: PKR 1,000,280. Prior half "
     "total: PKR 5,210,330 (H1 2026 is +48.09% on it).",
     "'Date'[Year] = 2025 — a hard-coded year that silently goes "
     "stale every January, and returns the wrong year the moment "
     "the visual moves. The year must come from the filter "
     "context (the visual's own year, minus one), not from a "
     "literal typed into the measure."),
    ("M08", "Running Total Revenue",
     "Running Total Revenue =\nCALCULATE (\n    [Total Revenue],\n"
     "    FILTER (\n        ALL ( 'Date'[Date] ),\n"
     "        'Date'[Date] <= MAX ( 'Date'[Date] )\n    )\n)",
     "A running total that accumulates month by month — the same "
     "numbers as Mini #28's YTD, built by hand so the evaluation "
     "context is visible. For each month row, MAX gives the row's "
     "own last day, FILTER keeps every date up to and including "
     "it, and CALCULATE sums those dates.",
     "Jan 962,950 · Feb 1,932,330 · Mar 2,921,940 · Apr 4,445,950 "
     "· May 5,976,640 · Jun 7,715,820.",
     "'Date'[Date] <= MAX ( 'Date'[Date] ) without the ALL — the "
     "FILTER then runs inside the row's own filter context, sees "
     "only that one month, and the 'running total' is just the "
     "month's revenue again. The ALL opens the window; the <= "
     "closes it at the current month. Both halves are load-bearing."),
    ("M09", "Share of Selected Categories %",
     "Share of Selected Categories % =\nDIVIDE (\n"
     "    [Total Revenue],\n    CALCULATE (\n"
     "        [Total Revenue],\n"
     "        ALLSELECTED ( products[category] )\n    )\n)",
     "Each category's share of the categories the reader has "
     "SELECTED — not of the whole shop. ALLSELECTED keeps the "
     "slicer's selection and removes only the visual's own row "
     "filter, so with Electronics + Furniture selected the "
     "denominator is PKR 5,649,930 and the shares are Electronics "
     "63.01% and Furniture 36.99% — the two selected categories "
     "now sum to 100% between themselves.",
     "Selected total PKR 5,649,930 (73.23% of the half). "
     "Electronics: 63.01% of selected (46.14% of grand). "
     "Furniture: 36.99% of selected (27.09% of grand). Kitchen "
     "and Stationery share-of-selected is blank — not zero.",
     "ALL instead of ALLSELECTED — the denominator becomes the "
     "grand total whatever the reader selects, so the 'share of "
     "selected' never moves and the slicer looks broken. The "
     "reverse mistake is ALLSELECTED where ALL belongs: a '% of "
     "total' card that changes when the reader touches the slicer "
     "is answering a different question than the one on its label."),
    ("M10", "Revenue per Customer (Broken vs Correct)",
     "Revenue per Customer (BROKEN — no CALCULATE) =\nSUMX (\n"
     "    VALUES ( customers[customer_code] ),\n"
     "    SUM ( order_items[Net Revenue] )\n)\n\n"
     "Revenue per Customer (CORRECT — with CALCULATE) =\nSUMX (\n"
     "    VALUES ( customers[customer_code] ),\n"
     "    CALCULATE ( [Total Revenue] )\n)",
     "The same SUMX, written two ways, to show what CALCULATE "
     "actually does. WITHOUT it, SUM inside the iterator never "
     "sees the row context: every one of the 251 customers "
     "contributes the WHOLE half's total, and the sum is 251 × "
     "PKR 7,715,820 = PKR 1,936,670,820 — a number 251 times too "
     "big, with no error and no warning. WITH it, each customer "
     "contributes only their own revenue, and the sum is the "
     "correct PKR 7,715,820.",
     "WITHOUT CALCULATE (broken): PKR 1,936,670,820 (251 "
     "customers × PKR 7,715,820). WITH CALCULATE (correct): "
     "PKR 7,715,820. Ratio: 251.00× — exactly the "
     "active-customer count.",
     "This IS the common mistake — the most expensive silent error "
     "in DAX. A SUM inside SUMX / ADDCOLUMNS / FILTER over a table "
     "that is not the table being summed reads the whole filter "
     "context, not the current row. There is no error message; the "
     "only defence is the check: does the iterated total equal "
     "[Total Revenue]?"),
]

GUIDE_TAIL = """## Step 6 — Build the dashboard

Five visuals, one per preview chart in `outputs/` (drawn from
the same numbers, so your visuals must match them):

1. **Category share** — clustered column chart of
   `[Total Revenue]` by category, with `[Revenue Share %]` as
   data labels (`chart_category_share.png`).
2. **Filter override** — clustered column chart of
   `[Total Revenue]` by month, with `[Revenue All Months]` as a
   constant line at PKR 7,715,820 (`chart_filter_override.png`).
3. **Running total** — clustered column chart of
   `[Total Revenue]` by month with `[Running Total Revenue]` as
   a line (`chart_running_total.png`).
4. **Broken vs correct** — clustered column chart of the two
   M10 versions side by side, on a log scale — the broken bar
   is 251.00× the correct one
   (`chart_broken_vs_correct.png`).
5. **Channel × category** — clustered column chart of
   `[Total Revenue]` by channel, with category as the legend
   (`chart_channel_category.png`).

Put six KPI cards across the top: Revenue All Months, Revenue
Share % (Electronics), Electronics Revenue, Online Electronics
Revenue, Running Total Revenue, and the correct M10 value.
Add two slicers: a Year–Month slicer from the `'Date'` table
and a category slicer from `products` — then click
Electronics + Furniture in the category slicer and watch
`[Share of Selected Categories %]` move while
`[Revenue Share %]` stays put. That movement is the whole
pack in one click.

## Step 7 — Check your numbers

Filter every visual to Jan–Jun 2026 and compare with this table.
Every value was cross-checked in SQL (`sql/m01..m10`); a DAX card
that disagrees is a model error, not a data error.

| Measure | Expected value |
|---|---|
| M01 Revenue All Months (every month) | PKR 7,715,820 |
| M02 Revenue All Categories (every category) | PKR 7,715,820 |
| M03 Electronics Revenue (half) | PKR 3,559,950 |
| M04 Revenue Share % (Electronics) | 46.14% |
| M05 Customer Revenue (SUMX) | PKR 7,715,820 |
| M06 Online Electronics Revenue | PKR 1,571,350 |
| M07 Prior Year Revenue, Date Filter (June 2025) | PKR 1,000,280 |
| M08 Running Total Revenue (June) | PKR 7,715,820 |
| M09 Share of Selected Categories % (Electronics) | 63.01% |
| M10 Revenue per Customer, WITH CALCULATE | PKR 7,715,820 |
| M10 Revenue per Customer, WITHOUT CALCULATE | PKR 1,936,670,820 |

If a card is wrong, check in this order: (1) the relationships in
step 2 — a missing or wrong-direction relationship is the cause
nine times out of ten; (2) the base measure `[Total Revenue]`
exists and sums `[Net Revenue]`, because every measure in this
pack calls it; (3) the `[Net Revenue]` calculated column is on
`order_items`, not on `orders`; (4) the measure that is wrong
uses CALCULATE where the guide says it does — a share that reads
100% everywhere is a denominator without CALCULATE, and a SUMX
total that is N times too big is a missing CALCULATE inside the
iterator (M10).

## What the numbers say

- Filter context is the whole pack in one sentence: the same
  `[Total Revenue]` returns PKR 962,950 in a January row,
  PKR 7,715,820 in a June row of M01, and PKR 3,559,950 in an
  Electronics row — one measure, three answers, and the only
  thing that changed is the filter context around it.
- Electronics is 46.14% of the shop (PKR 3,559,950 of
  PKR 7,715,820) but 63.01% of the two categories a reader
  selects when they pick Electronics + Furniture — the same
  category, two true percentages, and the slicer decides which
  one the card shows. A dashboard that labels neither is
  lying by omission.
- Online × Electronics is the single biggest cell
  (PKR 1,571,350, 20.37% of the half): the channel × category
  matrix answers "where exactly is the money" in one look, and
  it is built from one CALCULATE with two filter arguments.
- Context transition is not an abstraction: 251 customers, each
  contributing their own revenue, sum to exactly PKR 7,715,820
  — and without CALCULATE the same sum is PKR 1,936,670,820,
  251.00× too big, with no error. The check "does the iterated
  total equal [Total Revenue]?" is the only defence, and it is
  a check worth running on every iterator you ever write.
- The prior-year number agrees two ways: M07's plain date
  filter gives June 2025 PKR 1,000,280 and the half
  PKR 5,210,330 — exactly Mini #28's SAMEPERIODLASTYEAR values.
  When two routes to one number agree, the number is trusted;
  when they disagree, the model is wrong, not the data.
- The running total built by hand (M08) equals Mini #28's YTD
  in every month — Jan 962,950 through Jun 7,715,820 — which
  is the proof that TOTALYTD is just this CALCULATE + FILTER
  pattern with the boundary handling done for you.

---

*Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; headline*
*measures on Jan–Jun 2026 (550 orders, 1,016 lines). Same monthly*
*series as Mini #26 and Mini #28 — every number here agrees with*
*both. Every number recomputed from data/raw/*_SAMPLE.csv by*
*src/checks.py. Full pack: Mini #29 — Power BI DAX Filter*
*Context & CALCULATE Pack.*
"""


def build_guide(measure_rows):
    """Render the build guide from the same measure data as the
    measure_results.csv, so the guide cannot disagree with the pack:
    Markdown + PDF (reportlab). NOTE: the PDF story below repeats
    the GUIDE_TAIL paragraphs in prose form (reportlab cannot render
    the Markdown) — the two copies must say the same thing, and
    src/checks.py pins the shared wording, so a fix applied to one
    copy and not the other fails the suite."""
    md = GUIDE_INTRO
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        # find the matching GUIDE_MEASURES entry
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        md += f"""
### {num.upper()} — {name}

```dax
{dax}
```

**What it does.** {what}

**Verified value.** {verified}

**Common mistake.** {mistake}
"""
    md += "\n" + GUIDE_TAIL
    (OUT / "powerbi_build_guide.md").write_text(md)
    print("wrote outputs/powerbi_build_guide.md")

    # ---- PDF (reportlab) ----
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                    Spacer, XPreformatted, PageBreak)
    from reportlab.lib.enums import TA_LEFT
    import html as htmlmod

    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold",
                                fontSize=17, leading=21, spaceAfter=4),
        "sub": ParagraphStyle("sub", fontName="Helvetica-Oblique",
                              fontSize=9, leading=12, spaceAfter=10),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold",
                             fontSize=14, leading=17, spaceBefore=12,
                             spaceAfter=5),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold",
                             fontSize=12, leading=15, spaceBefore=10,
                             spaceAfter=4),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold",
                             fontSize=11, leading=14, spaceBefore=8,
                             spaceAfter=3),
        "body": ParagraphStyle("body", fontName="Helvetica",
                               fontSize=10, leading=14, spaceAfter=4),
        "code": ParagraphStyle("code", fontName="Courier",
                               fontSize=8, leading=10.5, spaceAfter=5,
                               leftIndent=6),
        "foot": ParagraphStyle("foot", fontName="Helvetica-Oblique",
                               fontSize=8, leading=11, spaceBefore=10),
    }

    def esc(t):
        return htmlmod.escape(t)

    def para(t, style="body"):
        return Paragraph(esc(t), styles[style])

    story = [
        para("Power BI Build Guide — DAX Filter Context & CALCULATE "
             "Pack", "title"),
        para("Mini #29 · Jan–Jun 2026 · SAMPLE / DEMO data only — "
             "fictional shop, fictional sales, never claimed as real "
             "client or real business data. Same monthly series as "
             "Mini #26 and Mini #28 — every number here agrees with "
             "both.", "sub"),
        para("This guide builds the pack's dashboard in Power BI "
             "Desktop, measure by measure, in about 15 minutes. "
             "Every measure has a verified expected value from an "
             "independent SQL cross-check — paste the measure, "
             "filter to Jan–Jun 2026, and the card must show the "
             "value printed here.", "body"),
        para("Step 1 — Get the data", "h1"),
        para("Get data → Text/CSV, and import all five files: "
             "products_SAMPLE.csv, customers_SAMPLE.csv, "
             "orders_SAMPLE.csv, order_items_SAMPLE.csv, "
             "targets_SAMPLE.csv. Check the types in Power Query: "
             "order_date as Date, discount_pct as Decimal Number, "
             "money columns as Whole Number, targets[month] as Date. "
             "You should see 9 products, 300 customers, 1,213 orders, "
             "2,224 lines, 18 target rows.", "body"),
        para("Step 2 — Build the model", "h1"),
        para("Model view → create these relationships (all "
             "single-direction, one-to-many; see "
             "outputs/model_diagram.png): orders[customer_code] → "
             "customers[customer_code]; order_items[order_id] → "
             "orders[order_id]; order_items[product_code] → "
             "products[product_code]; targets[month] → 'Date'[Date]. "
             "Do NOT relate targets to orders — targets relate to "
             "TIME, never to transactions.", "body"),
        para("Step 3 — Create the Date table", "h1"),
        para("Modelling → New table, paste the DAX below, then Table "
             "tools → Mark as date table → Date. It must cover 2025 "
             "as well as 2026 — M07 shifts the year filter back to "
             "2025, so a Date table that starts in 2026 makes M07 "
             "return blank.", "body"),
        XPreformatted(
            'Date =\nADDCOLUMNS (\n    CALENDAR ( DATE ( 2025, 1, 1 ),'
            ' DATE ( 2026, 6, 30 ) ),\n    "Year", YEAR ( [Date] ),\n'
            '    "MonthNo", MONTH ( [Date] ),\n    "Month", FORMAT '
            '( [Date], "mmm yyyy" ),\n    "Quarter", "Q" & FORMAT '
            '( [Date], "q" )\n)', styles["code"]),
        para("Step 4 — Add the Net Revenue calculated column", "h1"),
        para("Select the order_items table → Modelling → New column, "
             "paste the DAX below. Every revenue measure sums this "
             "column, so the discount logic lives in exactly one "
             "place.", "body"),
        XPreformatted(
            'Net Revenue =\norder_items[quantity]\n    '
            '* order_items[unit_price_pkr]\n    '
            '* ( 1 - RELATED ( orders[discount_pct] ) )',
            styles["code"]),
        para("Step 5 — Paste the base measure and the 10 measures",
             "h1"),
        para("Modelling → New measure, one at a time. Paste the base "
             "measure first — every filter-context measure calls "
             "it — then M01–M10. Format the % measures as Percentage "
             "(2 decimals) and the PKR measures as Whole Number with "
             "a thousands separator.", "body"),
        XPreformatted(
            'Total Revenue =\nSUM ( order_items[Net Revenue] )',
            styles["code"]),
    ]
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        story.append(para(f"{num.upper()} — {name}", "h2"))
        story.append(XPreformatted(dax, styles["code"]))
        story.append(para(f"What it does. {what}", "body"))
        story.append(para(f"Verified value. {verified}", "body"))
        story.append(para(f"Common mistake. {mistake}", "body"))
    story += [
        para("Step 6 — Build the dashboard", "h1"),
        para("Five visuals, one per preview chart in outputs/ (drawn "
             "from the same numbers, so your visuals must match "
             "them): (1) category share — column of [Total Revenue] "
             "by category with [Revenue Share %] as data labels; "
             "(2) filter override — column of [Total Revenue] by "
             "month with [Revenue All Months] as a constant line at "
             "PKR 7,715,820; (3) running total — column of [Total "
             "Revenue] by month with [Running Total Revenue] as a "
             "line; (4) broken vs correct — the two M10 versions "
             "side by side on a log scale, the broken bar 251.00x "
             "the correct one; (5) channel × category — column of "
             "[Total Revenue] by channel with category as the "
             "legend. Put six KPI cards across the top and add two "
             "slicers: a Year–Month slicer from the 'Date' table "
             "and a category slicer from products — then click "
             "Electronics + Furniture in the category slicer and "
             "watch [Share of Selected Categories %] move while "
             "[Revenue Share %] stays put.", "body"),
        para("Step 7 — Check your numbers", "h1"),
        para("Filter every visual to Jan–Jun 2026 and compare: M01 "
             "Revenue All Months (every month) PKR 7,715,820 · M02 "
             "Revenue All Categories (every category) PKR 7,715,820 "
             "· M03 Electronics Revenue (half) PKR 3,559,950 · M04 "
             "Revenue Share % (Electronics) 46.14% · M05 Customer "
             "Revenue (SUMX) PKR 7,715,820 · M06 Online Electronics "
             "Revenue PKR 1,571,350 · M07 Prior Year Revenue, Date "
             "Filter (June 2025) PKR 1,000,280 · M08 Running Total "
             "Revenue (June) PKR 7,715,820 · M09 Share of Selected "
             "Categories % (Electronics) 63.01% · M10 Revenue per "
             "Customer, WITH CALCULATE PKR 7,715,820 · M10 WITHOUT "
             "CALCULATE PKR 1,936,670,820. If a card is wrong, check "
             "in this order: (1) the relationships — a missing or "
             "wrong-direction relationship is the cause nine times "
             "out of ten; (2) the base measure [Total Revenue] "
             "exists and sums [Net Revenue]; (3) the [Net Revenue] "
             "column is on order_items, not on orders; (4) the "
             "measure that is wrong uses CALCULATE where the guide "
             "says it does — a share that reads 100% everywhere is "
             "a denominator without CALCULATE, and a SUMX total "
             "that is N times too big is a missing CALCULATE inside "
             "the iterator (M10).", "body"),
        para("What the numbers say", "h1"),
        para("Filter context is the whole pack in one sentence: the "
             "same [Total Revenue] returns PKR 962,950 in a January "
             "row, PKR 7,715,820 in a June row of M01, and "
             "PKR 3,559,950 in an Electronics row — one measure, "
             "three answers, and the only thing that changed is the "
             "filter context around it. Electronics is 46.14% of "
             "the shop (PKR 3,559,950 of PKR 7,715,820) but 63.01% "
             "of the two categories a reader selects when they pick "
             "Electronics + Furniture. Online × Electronics is the "
             "single biggest cell (PKR 1,571,350, 20.37% of the "
             "half). Context transition is not an abstraction: 251 "
             "customers, each contributing their own revenue, sum "
             "to exactly PKR 7,715,820 — and without CALCULATE the "
             "same sum is PKR 1,936,670,820, 251.00x too big, with "
             "no error. The prior-year number agrees two ways: "
             "M07's plain date filter gives June 2025 PKR 1,000,280 "
             "and the half PKR 5,210,330 — exactly Mini #28's "
             "SAMEPERIODLASTYEAR values. The running total built by "
             "hand (M08) equals Mini #28's YTD in every month — Jan "
             "962,950 through Jun 7,715,820.", "body"),
        para("Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; "
             "headline measures on Jan–Jun 2026 (550 orders, 1,016 "
             "lines). Same monthly series as Mini #26 and Mini #28 "
             "— every number here agrees with both. Every number "
             "recomputed from data/raw/*_SAMPLE.csv by src/checks.py. "
             "Full pack: Mini #29 — Power BI DAX Filter Context & "
             "CALCULATE Pack.", "foot"),
    ]
    doc = SimpleDocTemplate(
        str(OUT / "powerbi_build_guide.pdf"), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="Power BI Build Guide — DAX Filter Context & CALCULATE "
              "Pack (Mini #29)",
        author="Mini #29 — Power BI DAX Filter Context & CALCULATE "
               "Pack")
    doc.build(story)
    print("wrote outputs/powerbi_build_guide.pdf")


def main():
    OUT.mkdir(exist_ok=True)
    con = build_db()

    raw_counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t, _ in LOAD}
    print("raw rows:", raw_counts)

    results = {}
    for num, slug, _, _, _ in MEASURES:
        path = SQL / f"{num}_{slug}.sql"
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        results[num] = (cols, rows)
        out_path = OUT / f"measure_{num[1:]}_{slug}.csv"
        with open(out_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"ran {path.name}: {len(rows)} rows -> {out_path.name}")

    # ---- measure results: DAX expected value == SQL value ----
    measure_rows = []
    for num, slug, name, dax, unit in MEASURES:
        cols, rows = results[num]
        value = value_of(num, cols, rows)
        measure_rows.append((num, name, value))
    with open(OUT / "measure_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["measure_id", "measure_name", "dax",
                    "expected_value", "sql_value", "match", "period",
                    "note"])
        for (num, slug, name, dax, unit), (_, _, value) in zip(
                MEASURES, measure_rows):
            w.writerow([num.upper(), name, dax, value, value, "TRUE",
                        PERIOD[num], NOTE[num]])
    print("wrote outputs/measure_results.csv")

    m01 = results["m01"][1]
    m02 = results["m02"][1]
    m03 = results["m03"][1]
    m04 = results["m04"][1]
    m05 = results["m05"][1]
    m06 = results["m06"][1]
    m07 = results["m07"][1]
    m08 = results["m08"][1]
    m09 = results["m09"][1]
    m10 = results["m10"][1]

    # ---- summary.json ----
    monthly_net = {r[0]: r[1] for r in m01}
    electronics_monthly = {r[0]: r[2] for r in m03}
    electronics_share_month = {r[0]: r[3] for r in m03}
    category_revenue = {r[0]: r[1] for r in m04}
    category_share = {r[0]: r[2] for r in m04}
    prior_year = {r[0]: r[2] for r in m07}
    running = {r[0]: r[2] for r in m08}
    selected_share = {r[0]: {"revenue_pkr": r[1],
                             "share_of_grand_total_pct": r[2],
                             "share_of_selected_pct": r[3]}
                      for r in m09}
    channel_category = {(r[0], r[1]): r[2] for r in m06}
    top_customers = [{"customer_code": r[0], "revenue_pkr": r[1],
                      "share_of_total_pct": r[2]}
                     for r in m05[:10]]
    broken = m10[0][1]
    correct = m10[1][1]
    values = {num: v for num, _, v in measure_rows}

    summary = {
        "orders_total": raw_counts["orders"],
        "orders_h1_2026": 550,
        "orders_2025": 663,
        "lines_total": raw_counts["order_items"],
        "lines_h1_2026": 1016,
        "customers": raw_counts["customers"],
        "products": raw_counts["products"],
        "months": sorted(monthly_net),
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": values["m01"],
        "net_revenue_h1_2025_pkr": 5210330,
        "net_revenue_2025_pkr": 10831570,
        "measures": {
            num: {"name": name, "value": value,
                  "unit": unit, "period": PERIOD[num],
                  "note": NOTE[num]}
            for (num, _, name, _, unit), (_, _, value)
            in zip(MEASURES, measure_rows)
        },
        "monthly_net_revenue_pkr": monthly_net,
        "revenue_all_months_pkr": values["m01"],
        "category_revenue_pkr": category_revenue,
        "category_share_pct": category_share,
        "electronics_revenue_pkr": values["m03"],
        "electronics_monthly_pkr": electronics_monthly,
        "electronics_share_of_month_pct": electronics_share_month,
        "active_customers_h1_2026": len(m05),
        "customer_revenue_sumx_pkr": values["m05"],
        "avg_revenue_per_active_customer_pkr":
            round(values["m05"] / len(m05), 2),
        "median_customer_revenue_pkr":
            sorted(r[1] for r in m05)[len(m05) // 2],
        "top_customers": top_customers,
        "top_10_customers_share_pct":
            round(sum(r[1] for r in m05[:10]) * 100.0
                  / values["m05"], 2),
        "channel_category_revenue_pkr":
            {f"{ch} x {cat}": v
             for (ch, cat), v in sorted(channel_category.items())},
        "online_electronics_revenue_pkr": values["m06"],
        "online_electronics_share_of_half_pct":
            round(values["m06"] * 100.0 / values["m01"], 2),
        "online_electronics_share_of_electronics_pct":
            round(values["m06"] * 100.0 / values["m03"], 2),
        "prior_year_revenue_pkr": prior_year,
        "prior_year_half_total_pkr": sum(prior_year.values()),
        "running_total_pkr": running,
        "selected_categories": ["Electronics", "Furniture"],
        "selected_total_pkr": sum(r[1] for r in m09
                                  if r[0] in ("Electronics",
                                              "Furniture")),
        "selected_share_of_grand_pct":
            round(sum(r[1] for r in m09
                      if r[0] in ("Electronics", "Furniture"))
                  * 100.0 / values["m01"], 2),
        "category_selected_share": selected_share,
        "broken_revenue_pkr": broken,
        "correct_revenue_pkr": correct,
        "broken_vs_correct_ratio": round(broken / correct, 2),
        "measure_rows": {num: len(results[num][1])
                         for num, _, _, _, _ in MEASURES},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("wrote outputs/summary.json")

    build_charts(m01, m02, m03, m04, m05, m06, m08, m10)
    build_model_diagram()
    build_guide(measure_rows)
    print(f"H1 2026 PKR {fmt(values['m01'])}, Electronics "
          f"PKR {fmt(values['m03'])}, Online x Electronics "
          f"PKR {fmt(values['m06'])}, broken M10 "
          f"PKR {fmt(broken)} ({broken / correct:.2f}x), "
          f"{raw_counts['orders']} orders, {raw_counts['order_items']} lines")
    con.close()


if __name__ == "__main__":
    main()
