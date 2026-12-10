# Mini #29 — Power BI DAX Filter Context & CALCULATE Pack

**Status:** built, verified locally — publish pending

**SAMPLE / DEMO data only.** Fictional store, fictional sales,
fictional targets. Never claimed as real client work.

**Why this pack:** Mini #26 taught the 10 business measures and
Mini #28 taught the 10 time functions — but both of them run on
an engine this library had never taught on its own: filter
context, CALCULATE, and context transition. A share measure
that reads 100% everywhere, a SUMX total that is N times too
big, a slicer that a card ignores — every one of those is a
filter-context bug, and every one of them fails silently, with
no error. This pack is that engine, taught as 10 measures on
the same Noor Electronics series: each one with a plain-English
explanation of what it does and WHEN to use it, a verified
expected value on SAMPLE data, and the common mistake that
breaks it (usually a missing CALCULATE, or an ALL that removes
one filter too many). Every measure ships as its own `.sql`
file that computes the same result independently, so anyone can
check the DAX answer against SQL — the DAX value is never taken
on trust. The pack also ships a step-by-step build guide
(`outputs/powerbi_build_guide.md` + `.pdf`) that takes the
reader from five CSVs to a working dashboard in about
15 minutes (about 30 if Mini #28's model is not built yet).

This pack is the filter-context companion to Mini #26 and
Mini #28: it uses the SAME Noor Electronics monthly series
(same CSVs, same numbers), so every value here agrees with
Mini #26 and Mini #28. If Mini #26 and Mini #28 are the
vocabulary, this pack is the grammar.

## Business question

"Why does the same measure return different numbers in
different visuals — and how do I make it return the number I
actually mean?"

## What is inside

| File | What it does |
|---|---|
| `dax/filter_context_calculate.dax` | All 10 measures + the base measure, copy-paste ready, with the calculated column, the Date table, and one common-mistake note per measure |
| `outputs/powerbi_build_guide.md` | Step-by-step build: import → model → Date table → column → base measure → 10 measures → 5 visuals → check table |
| `outputs/powerbi_build_guide.pdf` | The same guide as a PDF (5 pages) |
| `outputs/measure_results.csv` | One row per measure: DAX, expected value, SQL value, match |
| `outputs/summary.json` | Every verified headline number, machine-readable |
| `outputs/test_results.json` | The automated check run: how many checks passed |
| `outputs/model_diagram.png` | The star schema — fact table, 4 dimensions, Date table |
| `outputs/chart_category_share.png` | Category revenue bars + share % labels |
| `outputs/chart_filter_override.png` | Monthly revenue bars + the flat M01 half-total line |
| `outputs/chart_running_total.png` | Monthly revenue bars + the M08 running-total line |
| `outputs/chart_broken_vs_correct.png` | M10 broken vs correct, log scale — 251.00× apart |
| `outputs/chart_channel_category.png` | Channel × category grouped bars, biggest cell labelled |
| `outputs/measure_01_revenue_all_months.csv` | M01 output — 6 rows, monthly revenue + half total on each |
| `outputs/measure_02_revenue_all_categories.csv` | M02 output — 4 rows, category revenue + half total on each |
| `outputs/measure_03_electronics_revenue.csv` | M03 output — 6 rows, monthly revenue + Electronics revenue |
| `outputs/measure_04_revenue_share.csv` | M04 output — 4 rows, category revenue + share % |
| `outputs/measure_05_customer_revenue_sumx.csv` | M05 output — 251 rows, one per active customer |
| `outputs/measure_06_online_electronics_revenue.csv` | M06 output — 12 rows, the channel × category matrix |
| `outputs/measure_07_prior_year_date_filter.csv` | M07 output — 6 rows, monthly revenue + prior-year month |
| `outputs/measure_08_running_total.csv` | M08 output — 6 rows, monthly revenue + running total |
| `outputs/measure_09_share_of_selected.csv` | M09 output — 4 rows, share of grand + share of selected |
| `outputs/measure_10_broken_vs_correct.csv` | M10 output — 2 rows, broken vs correct |
| `sql/m01_revenue_all_months.sql` | M01 — Revenue All Months (SQL cross-check) |
| `sql/m02_revenue_all_categories.sql` | M02 — Revenue All Categories |
| `sql/m03_electronics_revenue.sql` | M03 — Electronics Revenue |
| `sql/m04_revenue_share.sql` | M04 — Revenue Share % |
| `sql/m05_customer_revenue_sumx.sql` | M05 — Customer Revenue (SUMX) |
| `sql/m06_online_electronics_revenue.sql` | M06 — Online Electronics Revenue |
| `sql/m07_prior_year_date_filter.sql` | M07 — Prior Year Revenue, Date Filter |
| `sql/m08_running_total.sql` | M08 — Running Total Revenue |
| `sql/m09_share_of_selected.sql` | M09 — Share of Selected Categories % |
| `sql/m10_broken_vs_correct.sql` | M10 — Broken vs Correct |
| `data/schema.sql` | Clean typed schema — 5 tables, real keys |
| `data/raw/products_SAMPLE.csv` | 9 products, catalogue price + unit cost |
| `data/raw/customers_SAMPLE.csv` | 300 fictional customers, 12 cities |
| `data/raw/orders_SAMPLE.csv` | 1,213 orders, Jan 2025 – Jun 2026, with discount_pct |
| `data/raw/order_items_SAMPLE.csv` | 2,224 order lines |
| `data/raw/targets_SAMPLE.csv` | 18 monthly revenue targets |
| `data/demo.db` | SQLite database, rebuilt by `src/build.py` (not uploaded to GitHub) |
| `data/README.md` | Data dictionary + the planted story + totals |
| `src/generate_data.py` | Regenerates all SAMPLE CSVs (fixed seed 20261126, byte-identical to Mini #26 and Mini #28) |
| `src/build.py` | Builds the DB, runs all 10 queries, draws the charts + model diagram, renders the build guide (MD + PDF) + summary.json |
| `src/checks.py` | Checks as code — every number re-derived from the raw CSVs |
| `src/run_tests.py` | Test runner — runs checks.py, prints PASS/FAIL |
| `requirements.txt` | matplotlib + numpy + reportlab |

![Category share](outputs/chart_category_share.png)

## Key numbers (real numbers, recomputed from the raw CSVs)

| KPI | Value |
|---|---|
| Orders / lines / units (Jan 2025 – Jun 2026) | 1,213 / 2,224 / 3,319 |
| Orders / lines / units (H1 2026) | 550 / 1,016 / 1,511 |
| Net revenue (full period) | PKR 18,547,390 |
| Net revenue 2025 / H1 2026 | PKR 10,831,570 / PKR 7,715,820 |
| Net revenue H1 2025 | PKR 5,210,330 |
| Monthly net revenue, H1 2026 | Jan 962,950 · Feb 969,380 · Mar 989,610 · Apr 1,524,010 · May 1,530,690 · Jun 1,739,180 |
| Category revenue, H1 2026 | Electronics 3,559,950 (46.14%) · Furniture 2,089,980 (27.09%) · Kitchen 1,824,930 (23.65%) · Stationery 240,960 (3.12%) |
| Channel revenue, H1 2026 | Online 3,451,470 (44.73%) · Phone 2,348,680 (30.44%) · In-Store 1,915,670 (24.83%) |
| Online × Electronics (biggest cell) | PKR 1,571,350 — 20.37% of the half, 44.14% of Electronics |
| Active customers, H1 2026 | 251 of 300 — average PKR 30,740.32, median PKR 25,500 |
| Top customer / top 10 share | CUST-045 PKR 135,480 · top 10 are 13.25% of the half |
| Selected (Electronics + Furniture) | PKR 5,649,930 (73.23% of the half) — Electronics 63.01%, Furniture 36.99% of selected |
| Running total, H1 2026 | Jan 962,950 · Feb 1,932,330 · Mar 2,921,940 · Apr 4,445,950 · May 5,976,640 · Jun 7,715,820 |
| Prior-year months, H1 2025 | Jan 836,550 · Feb 795,100 · Mar 845,850 · Apr 903,650 · May 828,900 · Jun 1,000,280 |
| M10 broken vs correct | PKR 1,936,670,820 broken vs PKR 7,715,820 correct — 251.00× too big |
| Checks | 415 checks, all passing — run `python3 src/checks.py` |

## The 10 measures

| # | Measure | DAX (core) | Verified value |
|---|---|---|---|
| M01 | Revenue All Months | `CALCULATE ( [Total Revenue], ALL ( 'Date'[Month] ) )` | PKR 7,715,820 on every month row |
| M02 | Revenue All Categories | `CALCULATE ( [Total Revenue], ALL ( products[category] ) )` | PKR 7,715,820 on every category row |
| M03 | Electronics Revenue | `CALCULATE ( [Total Revenue], products[category] = "Electronics" )` | PKR 3,559,950 (half) |
| M04 | Revenue Share % | `DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALL ( products[category] ) ) )` | 46.14% (Electronics) |
| M05 | Customer Revenue (SUMX) | `SUMX ( VALUES ( customers[customer_code] ), CALCULATE ( [Total Revenue] ) )` | PKR 7,715,820 (251 customers) |
| M06 | Online Electronics Revenue | `CALCULATE ( [Total Revenue], orders[channel] = "Online", products[category] = "Electronics" )` | PKR 1,571,350 |
| M07 | Prior Year Revenue (Date Filter) | `CALCULATE ( [Total Revenue], 'Date'[Year] = MAX ( 'Date'[Year] ) - 1 )` | PKR 1,000,280 (June 2025) |
| M08 | Running Total Revenue | `CALCULATE ( [Total Revenue], FILTER ( ALL ( 'Date'[Date] ), 'Date'[Date] <= MAX ( 'Date'[Date] ) ) )` | PKR 7,715,820 (June) |
| M09 | Share of Selected Categories % | `DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALLSELECTED ( products[category] ) ) )` | 63.01% (Electronics of selected) |
| M10 | Revenue per Customer (Broken vs Correct) | `SUMX ( VALUES ( customers[customer_code] ), SUM ( ... ) )` vs `... CALCULATE ( [Total Revenue] )` | PKR 1,936,670,820 broken / PKR 7,715,820 correct |

## What the pack teaches

1. **One measure, three answers — the filter context decides.**
   `[Total Revenue]` returns PKR 962,950 in a January row,
   PKR 7,715,820 in a June row of M01, and PKR 3,559,950 in an
   Electronics row. Nothing in the measure changed; the filter
   context around it did. If a card shows a surprising number,
   the first question is always "what is filtering this visual?"
2. **CALCULATE is the only way to change the filter context.**
   A bare SUM never changes the context it is handed — that is
   why M02 without CALCULATE returns the category's own revenue
   instead of the total. Every "ignore this slicer", "only this
   category", "same period last year" requirement is a CALCULATE
   requirement.
3. **Override exactly the filter you mean, no more.** M01 uses
   ALL ( 'Date'[Month] ), not ALL ( 'Date' ): the first removes
   the month filter and keeps the Jan–Jun 2026 slicer
   (PKR 7,715,820); the second removes the slicer too and
   returns the full 18-month total (PKR 18,547,390). An ALL that
   is one column too wide is a wrong answer that looks right.
4. **A share needs two different filter contexts.** M04's
   numerator is the category's revenue, its denominator is the
   same measure with the category filter removed. DIVIDE (
   [Total Revenue], [Total Revenue] ) divides a number by itself
   and returns 100% everywhere — the single most common DAX bug
   in the wild, and this pack shows it, names it, and proves the
   fix by SQL.
5. **Context transition is what makes iterators work.** SUMX
   over 251 customers returns the correct half total only
   because CALCULATE turns each row context into a filter
   context (M05). Without it, the same SUMX returns 251 times
   the total (M10) — PKR 1,936,670,820, with no error and no
   warning. The check "does the iterated total equal
   [Total Revenue]?" is the only defence.
6. **Multiple filters in one CALCULATE are ANDed.** M06's two
   filter arguments narrow the context step by step: Online,
   then Electronics — PKR 1,571,350, the shop's biggest cell.
   The OR version of the same question is a different number
   entirely (PKR 5,440,070), so AND vs OR is a business
   question, not a syntax preference.
7. **A plain date filter reaches last year without a
   time-intelligence function.** M07 overrides the Year filter
   directly and returns exactly Mini #28's SAMEPERIODLASTYEAR
   values (June 2025 PKR 1,000,280, half PKR 5,210,330). When
   two routes to one number agree, the number is trusted; when
   they disagree, the model is wrong. The year must come from
   the filter context (MAX ( 'Date'[Year] ) − 1), never from a
   hard-coded literal that goes stale every January.
8. **A running total is a window you open and close by hand.**
   M08's ALL opens the window to the whole half and the <=
   closes it at the current month — and it returns exactly
   Mini #28's YTD in every month, which is the proof that
   TOTALYTD is just this pattern with the boundary handling done
   for you. Leave out the ALL and the "running total" is just
   the month again; compare month-name text instead of dates
   and the total scrambles alphabetically.
9. **ALLSELECTED is "share of what you are looking at".**
   Electronics is 46.14% of the shop but 63.01% of the two
   categories a reader selects — the same category, two true
   percentages, and the slicer decides which one the card shows.
   ALL in that denominator makes the slicer look broken; ALL
   where ALLSELECTED belongs makes a "% of total" card move
   when it should stay put.
10. **The broken measure is the lesson.** M10 exists to be
    pasted, watched reading 251.00× too big, and deleted. The
    ratio between the broken and correct versions is exactly
    the active-customer count (251) — which is how you spot this
    bug in the wild: if an iterated total is N times too big, N
    is the row count, and a CALCULATE is missing.

## Verified numbers

| KPI | Value |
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
| Checks | 415 checks, all passing — run `python3 src/checks.py` |

Verification: `python3 src/checks.py` — every headline number is
recomputed from the raw CSVs with the standard library only (no
pandas) and compared against every output CSV, summary.json,
measure_results.csv, the build guide (MD + PDF),
dax/filter_context_calculate.dax and this README; every query is
re-run against a freshly rebuilt database and its output
byte-compared with the shipped CSVs; the chart PNGs are checked
to be real PNGs of at least 800×500 px and over 10 KB; and the
generator re-run is byte-compared for determinism (see
`src/checks.py`).

## How to run it

1. Install the dependencies: `pip install -r requirements.txt`
   (matplotlib + numpy + reportlab; the checks themselves are
   standard library only).
2. Read `dax/filter_context_calculate.dax` — that is the
   deliverable — and `outputs/powerbi_build_guide.md` for the
   step-by-step build.
3. To regenerate the sample data: `python3 src/generate_data.py`.
4. To rebuild the database and re-run all 10 measures (charts +
   model diagram + guide included): `python3 src/build.py`.
5. To check it: `python3 src/checks.py`.
6. Or run the test suite: `python3 src/run_tests.py`.
7. To run a single measure by hand:
   `sqlite3 data/demo.db < sql/m04_revenue_share.sql`.
8. To practise on your own data: replace the raw CSVs (same
   columns) and re-run steps 4–6 only — do NOT re-run step 3, it
   regenerates the sample data and would overwrite your files.

## Two traps this pack teaches

- **A share that reads 100% everywhere is a denominator without
  CALCULATE.** DIVIDE ( [Total Revenue], [Total Revenue] ) divides
  a number by itself in the same filter context. The denominator
  must be evaluated in a different filter context — M04's
  CALCULATE + ALL — and the SQL cross-check proves the shares
  sum to exactly 100.00% (46.14 + 27.09 + 23.65 + 3.12).
- **A SUMX total that is N times too big is a missing CALCULATE.**
  M10's broken version returns PKR 1,936,670,820 — 251.00× the
  correct PKR 7,715,820 — because SUM inside the iterator never
  sees the row context. There is no error message; the only
  defence is the check "does the iterated total equal
  [Total Revenue]?", and the ratio between the two versions is
  exactly the row count (251 active customers).

## Limits

- **SAMPLE data only.** The store, the sales, the customers and
  the targets are invented to teach the measures.
- **The story is planted, not found.** Real business stories are
  messier — the promo effect, the weak category and the strong
  channel would overlap and need untangling. This pack plants
  each thread cleanly so the measure, not the untangling, is
  what gets practised.
- **One shop, 18 months, no prior-year promo.** 2025 has no
  Eid-sale promo, so the YoY comparison mixes a promo half with
  a quiet half — the pack says so instead of pretending the
  halves are like-for-like.
- **The .pbix is built by the reader, not shipped.** Power BI
  Desktop is Windows-only, so there is no `.pbix` file in this
  repo — the guide builds it step by step, and the check table
  in step 7 proves each measure landed correctly. The preview
  charts in `outputs/` are the visuals the guide tells the
  reader to build.
- **DAX is verified by SQL, not executed.** DAX runs inside
  Power BI, which this build cannot execute — so every expected
  value is computed independently in SQL and the guide's check
  table tells the reader exactly what each card must show. A DAX
  measure that returns a different number is a model error (see
  the guide's step 7), not a data error.
- **M09's selection is fixed in SQL, live in Power BI.** The SQL
  cross-check hard-codes the guide's demo selection
  (Electronics + Furniture) so the numbers can be verified; in
  Power BI the same measure follows whatever the reader's slicer
  selects. The 63.01% is the value for that demo selection, not
  a property of the data.
- **M07's year is relative to the visual.** The DAX takes the
  visual's own year minus one (MAX ( 'Date'[Year] ) − 1), so it
  returns 2025 only when the visual is filtered to 2026 — which
  is the point. The SQL cross-check fixes the pair 2026 → 2025
  for the same reason M09 fixes its selection: so the numbers
  can be verified.

## Published

Not published yet — built and verified locally 10 Dec 2026.
