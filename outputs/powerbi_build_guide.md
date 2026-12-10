# Power BI Build Guide — DAX Filter Context & CALCULATE Pack (Mini #29)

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

### M01 — Revenue All Months

```dax
CALCULATE ( [Total Revenue], ALL ( 'Date'[Month] ) )
```

**What it does.** The half's total revenue, shown on EVERY month row of a monthly visual. CALCULATE takes the filter context the visual hands it (one month) and REPLACES the Month filter with ALL('Date'[Month]) — 'forget which month, keep the rest'. The number stops moving with the month and becomes the total for the whole filtered period instead.

**Verified value.** PKR 7,715,820 on every month row (Jan–Jun 2026).

**Common mistake.** ALL ( 'Date' ) instead of ALL ( 'Date'[Month] ) — removing the filter on the whole Date table also removes the Jan–Jun 2026 slicer, so the measure returns the full 18-month total PKR 18,547,390 instead of the half's PKR 7,715,820. Override exactly the filter you mean to override, no more.

### M02 — Revenue All Categories

```dax
CALCULATE ( [Total Revenue], ALL ( products[category] ) )
```

**What it does.** The half's total revenue, shown on EVERY category row of a category visual — even when a slicer has a category selected. CALCULATE with ALL(products[category]) removes the category filter the slicer (or the visual's own rows) puts on, so every row shows the same grand total next to the category's own revenue.

**Verified value.** PKR 7,715,820 on every category row (Electronics 3,559,950 · Furniture 2,089,980 · Kitchen 1,824,930 · Stationery 240,960).

**Common mistake.** Writing the measure without CALCULATE at all — SUM ( order_items[Net Revenue] ) in a category row returns that category's revenue, not the total, because a bare aggregation never changes the filter context it is handed.

### M03 — Electronics Revenue

```dax
CALCULATE ( [Total Revenue], products[category] = "Electronics" )
```

**What it does.** Revenue for ONE category, in a single measure, wherever it is placed. CALCULATE adds a filter — products[category] = "Electronics" — on top of whatever filter context already exists, so the measure returns Electronics' revenue for the current month, quarter or half, and returns it even in a visual that has no category on it at all.

**Verified value.** Half total PKR 3,559,950 (46.14% of the half). June alone: PKR 782,350 (44.98% of June's revenue).

**Common mistake.** FILTER ( products, products[category] = "Electronics" ) wrapped in CALCULATE when a plain filter argument does the same thing — the extra FILTER is slower and, inside an iterator, changes which rows are visible in ways that surprise beginners.

### M04 — Revenue Share %

```dax
DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALL ( products[category] ) ) )
```

**What it does.** Each category's share of the half's revenue, as a percent. The numerator is [Total Revenue] in the current filter context (the category on the row); the denominator is M02 — the same measure with the category filter removed — so the division is 'this row's revenue / the whole half's revenue'.

**Verified value.** Electronics 46.14% · Furniture 27.09% · Kitchen 23.65% · Stationery 3.12%. Shares sum to 100.00%.

**Common mistake.** DIVIDE ( [Total Revenue], [Total Revenue] ) — numerator and denominator in the SAME filter context, so every row divides a number by itself and returns 100%. The denominator must be evaluated in a DIFFERENT filter context, and only CALCULATE can change the context.

### M05 — Customer Revenue (SUMX)

```dax
SUMX ( VALUES ( customers[customer_code] ), CALCULATE ( [Total Revenue] ) )
```

**What it does.** Iterates the customers who ordered in the current filter context (251 in Jan–Jun 2026) and, for each one, evaluates [Total Revenue] — and CALCULATE turns the row context of the iteration into a filter context, so each customer contributes only THEIR OWN revenue. The sum is the half total again, PKR 7,715,820 — which is the proof the transition worked.

**Verified value.** SUMX total PKR 7,715,820 (= [Total Revenue]). Active customers 251. Average per customer PKR 30,740.32. Median customer PKR 25,500. Top customer CUST-045: PKR 135,480. Top 10 customers: 13.25% of the half.

**Common mistake.** SUMX ( VALUES ( customers[customer_code] ), SUM ( order_items[Net Revenue] ) ) — a bare SUM inside the iterator (see M10). Without CALCULATE the row context never becomes a filter context, SUM returns the whole half's total for every customer, and the result is 251 times too big.

### M06 — Online Electronics Revenue

```dax
CALCULATE ( [Total Revenue], orders[channel] = "Online", products[category] = "Electronics" )
```

**What it does.** Revenue where TWO conditions hold at once — channel is Online AND category is Electronics. CALCULATE takes several filter arguments and ANDs them: each one narrows the filter context a step further. The answer is the shop's single biggest channel × category cell.

**Verified value.** PKR 1,571,350: 20.37% of the half, and 44.14% of all Electronics revenue.

**Common mistake.** Two CALCULATE calls nested to add two filters — which works but hides the intent, and in longer chains the inner filter can be overridden by the outer one in ways that are hard to read. One CALCULATE, one filter argument per condition, is the form to write.

### M07 — Prior Year Revenue (Date Filter)

```dax
CALCULATE ( [Total Revenue], 'Date'[Year] = MAX ( 'Date'[Year] ) - 1 )
```

**What it does.** The same period one year ago, reached by overriding the YEAR filter directly. The year comes from the filter context itself — the visual's own year, minus one — so in a monthly visual the Month filter stays put: June 2026 shows June 2025, and the half shows Jan–Jun 2025. The same answer Mini #28's M04 gives with SAMEPERIODLASTYEAR — two routes to one number, and this pack proves they agree.

**Verified value.** June 2026 prior-year month: PKR 1,000,280. Prior half total: PKR 5,210,330 (H1 2026 is +48.09% on it).

**Common mistake.** 'Date'[Year] = 2025 — a hard-coded year that silently goes stale every January, and returns the wrong year the moment the visual moves. The year must come from the filter context (the visual's own year, minus one), not from a literal typed into the measure.

### M08 — Running Total Revenue

```dax
CALCULATE ( [Total Revenue], FILTER ( ALL ( 'Date'[Date] ), 'Date'[Date] <= MAX ( 'Date'[Date] ) ) )
```

**What it does.** A running total that accumulates month by month — the same numbers as Mini #28's YTD, built by hand so the evaluation context is visible. For each month row, MAX gives the row's own last day, FILTER keeps every date up to and including it, and CALCULATE sums those dates.

**Verified value.** Jan 962,950 · Feb 1,932,330 · Mar 2,921,940 · Apr 4,445,950 · May 5,976,640 · Jun 7,715,820.

**Common mistake.** 'Date'[Date] <= MAX ( 'Date'[Date] ) without the ALL — the FILTER then runs inside the row's own filter context, sees only that one month, and the 'running total' is just the month's revenue again. The ALL opens the window; the <= closes it at the current month. Both halves are load-bearing.

### M09 — Share of Selected Categories %

```dax
DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALLSELECTED ( products[category] ) ) )
```

**What it does.** Each category's share of the categories the reader has SELECTED — not of the whole shop. ALLSELECTED keeps the slicer's selection and removes only the visual's own row filter, so with Electronics + Furniture selected the denominator is PKR 5,649,930 and the shares are Electronics 63.01% and Furniture 36.99% — the two selected categories now sum to 100% between themselves.

**Verified value.** Selected total PKR 5,649,930 (73.23% of the half). Electronics: 63.01% of selected (46.14% of grand). Furniture: 36.99% of selected (27.09% of grand). Kitchen and Stationery share-of-selected is blank — not zero.

**Common mistake.** ALL instead of ALLSELECTED — the denominator becomes the grand total whatever the reader selects, so the 'share of selected' never moves and the slicer looks broken. The reverse mistake is ALLSELECTED where ALL belongs: a '% of total' card that changes when the reader touches the slicer is answering a different question than the one on its label.

### M10 — Revenue per Customer (Broken vs Correct)

```dax
SUMX ( VALUES ( customers[customer_code] ), CALCULATE ( [Total Revenue] ) )
```

**What it does.** The same SUMX, written two ways, to show what CALCULATE actually does. WITHOUT it, SUM inside the iterator never sees the row context: every one of the 251 customers contributes the WHOLE half's total, and the sum is 251 × PKR 7,715,820 = PKR 1,936,670,820 — a number 251 times too big, with no error and no warning. WITH it, each customer contributes only their own revenue, and the sum is the correct PKR 7,715,820.

**Verified value.** WITHOUT CALCULATE (broken): PKR 1,936,670,820 (251 customers × PKR 7,715,820). WITH CALCULATE (correct): PKR 7,715,820. Ratio: 251.00× — exactly the active-customer count.

**Common mistake.** This IS the common mistake — the most expensive silent error in DAX. A SUM inside SUMX / ADDCOLUMNS / FILTER over a table that is not the table being summed reads the whole filter context, not the current row. There is no error message; the only defence is the check: does the iterated total equal [Total Revenue]?

## Step 6 — Build the dashboard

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
