# Mini #29 — data dictionary (SAMPLE / DEMO only)

Fictional store "Noor Electronics" — the same made-up Pakistani
electronics store as Mini #1 / #3 / #15 / #22 / #23 / #24 / #25 /
#26 / #28, Jan 2025 – Jun 2026. The store, the sales, the
customers and the targets are invented for teaching — the DAX
measures are real, the business is not. Never claimed as real client
or real business data. Regenerate exactly with
`python3 src/generate_data.py` (deterministic seed 20261126, no
randomness at run time). Build the database and run all 10
measures with `python3 src/build.py`.

## Why this dataset has 18 months — and why it is Mini #26's and Mini #28's data

This pack is the filter-context companion to Mini #26 and
Mini #28: it reuses their CSVs byte-for-byte (same shop, same
products, same prices, same seed), so every number here agrees
with Mini #26 and Mini #28 and the three packs cross-check each
other. The 18 months matter here for a different reason than in
Mini #28: M07 shifts the year filter back to 2025, so a
6-month dataset could not prove the prior-year comparison at
all — and M01's ALL would have nothing to override if the
slicer could not be told apart from the whole series. Headline
measures are computed on Jan–Jun 2026 (the "current half",
550 orders / 1,016 lines); 2025 exists as the comparison year
and as the proof that an ALL one column too wide returns the
full 18-month total (PKR 18,547,390) instead of the half.

## The planted story (discoverable by query, never asserted)

| Story thread | Planted how | Where to see it |
|---|---|---|
| Discount-driven volume spike | Apr–May 2026 "Eid sale": most orders 20–30% off; monthly order volume rises ~70% on Q1 | m01, m08 — Q2 orders 345 vs Q1 205 |
| Electronics is nearly half the shop | Electronics 46.14% of the half (PKR 3,559,950); Stationery 3.12% | m03, m04 — the share measure's numerator and denominator |
| Online is the strong channel | Online 44.73% of revenue; Online × Electronics is the biggest cell (PKR 1,571,350) | m06 — the two-filter CALCULATE |
| 251 customers, one big one | 251 of 300 customers ordered in the half; top customer CUST-045 spent PKR 135,480; median PKR 25,500 | m05, m10 — the SUMX iteration and its broken twin |
| The slicer changes the answer | Electronics is 46.14% of the shop but 63.01% of Electronics + Furniture | m09 — ALLSELECTED vs ALL |
| The broken SUMX is 251× too big | Without CALCULATE the same SUMX returns PKR 1,936,670,820 | m10 — the teaching contrast |

## data/raw/products_SAMPLE.csv (9 rows)

| Column | Meaning |
|---|---|
| `product_code` | Product key, PRD-01 – PRD-09 |
| `name` | Product name |
| `category` | Electronics (4 products) / Furniture (2) / Kitchen (2) / Stationery (1) |
| `unit_price_pkr` | Catalogue price charged (PKR 1,200 – 18,000) |
| `unit_cost_pkr` | What the shop paid — the margin input (PKR 650 – 11,500) |

## data/raw/customers_SAMPLE.csv (300 rows)

| Column | Meaning |
|---|---|
| `customer_code` | Customer key, CUST-001 – CUST-300 |
| `name` | Fictional customer name (unique first+last combinations) |
| `city` | One of 12 Pakistani cities (Lahore weighted heaviest, 64 customers) |

## data/raw/orders_SAMPLE.csv (1,213 rows)

| Column | Meaning |
|---|---|
| `order_id` | Order number, 1–1,213, in date order |
| `customer_code` | Buyer — CUST-001 – CUST-300 |
| `order_date` | ISO date, 2025-01-01 – 2026-06-30 |
| `channel` | Online / Phone / In-Store (Online weighted 40%) |
| `discount_pct` | Order-level promo discount: 0.00, 0.10, 0.20 or 0.30 |

Orders per month: 2025 — Jan 48 · Feb 52 · Mar 50 · Apr 55 · May 58 ·
Jun 54 · Jul 52 · Aug 56 · Sep 53 · Oct 57 · Nov 60 · Dec 68 (663);
2026 — Jan 65 · Feb 72 · Mar 68 · Apr 118 · May 122 · Jun 105 (550).
Discount menu (designed weights in `src/generate_data.py` — the
realised shares differ by a few points on the random draw):
2025 — 80% full price, 20% at 10% off; Jan–Mar 2026 — 85% full
price, 15% at 10% off; Apr–May 2026 promo — 35% full price, 40%
at 20% off, 25% at 30% off; Jun 2026 — 70% full price, 20% at
10% off, 10% at 20% off. Realised: 2025 20.1% at 10% off;
Jan–Mar 2026 17.1% at 10% off; Apr–May 2026 31.2% full price,
42.5% at 20% off, 26.2% at 30% off; Jun 2026 21.0% at 10% off,
15.2% at 20% off.

## data/raw/order_items_SAMPLE.csv (2,224 rows)

| Column | Meaning |
|---|---|
| `line_id` | Order-line number, 1–2,224 |
| `order_id` | Order the line belongs to (1–3 lines per order) |
| `product_code` | Product — PRD-01 – PRD-09 |
| `quantity` | Units on the line, 1–3 |
| `unit_price_pkr` | Price charged — always the catalogue price |

Line revenue: gross = `quantity × unit_price_pkr`; net =
`gross × (1 − discount_pct)` where the discount comes from the
line's order; cost = `quantity × unit_cost_pkr`; profit =
`net − cost`. Net revenue is always a whole rupee: every price
is a multiple of PKR 100 and every discount is 0/10/20/30%.

## data/raw/targets_SAMPLE.csv (18 rows)

| Column | Meaning |
|---|---|
| `month` | First day of the month, YYYY-MM-01 (the join key to a Power BI Date table) |
| `target_revenue_pkr` | Planned revenue for that month |

Targets were set from a planned growth path BEFORE the orders
were generated — 2025 grows ~3.5% a month off a PKR 750,000 base,
2026 steps up with the bigger half and peaks in the promo month
(May PKR 1,600,000). They are a plan, not a measurement: actuals
beat some months and miss others, which is what a real budget
looks like. H1 2026 target total: PKR 7,850,000. (Targets are
carried over from Mini #26 for model completeness; no measure
in this pack reads them — filter context compares contexts,
not plans.)

## data/schema.sql

Clean, typed schema with real primary/foreign keys — products,
customers, orders, order_items, targets. `data/demo.db` is built
from it by `src/build.py` and is rebuildable at any time; it is not
uploaded to GitHub.

## Totals (verified)

- 1,213 orders, 2,224 lines, 3,319 units, 300 customers, 9 products.
- Gross revenue PKR 19,531,600; discounts PKR 984,210 (5.04% of
  gross); net revenue PKR 18,547,390.
- 2025: 663 orders, net PKR 10,831,570. H1 2026: 550 orders,
  1,016 lines, net PKR 7,715,820; H1 2025 net PKR 5,210,330
  (YoY +48.09%).
- Monthly net, H1 2026: Jan 962,950 · Feb 969,380 · Mar 989,610 ·
  Apr 1,524,010 · May 1,530,690 · Jun 1,739,180.
- Monthly net, 2025: Jan 836,550 · Feb 795,100 · Mar 845,850 ·
  Apr 903,650 · May 828,900 · Jun 1,000,280 · Jul 1,045,210 ·
  Aug 773,570 · Sep 799,210 · Oct 793,400 · Nov 1,263,760 ·
  Dec 946,090.
- Category revenue, H1 2026: Electronics 3,559,950 (46.14%) ·
  Furniture 2,089,980 (27.09%) · Kitchen 1,824,930 (23.65%) ·
  Stationery 240,960 (3.12%). Shares sum to 100.00%.
- Channel revenue, H1 2026: Online 3,451,470 (44.73%) · Phone
  2,348,680 (30.44%) · In-Store 1,915,670 (24.83%).
- Channel × category, H1 2026: Online × Electronics 1,571,350 ·
  Online × Furniture 940,320 · Online × Kitchen 845,600 ·
  Online × Stationery 94,200 · Phone × Electronics 1,129,750 ·
  Phone × Furniture 556,140 · Phone × Kitchen 578,190 ·
  Phone × Stationery 84,600 · In-Store × Electronics 858,850 ·
  In-Store × Furniture 593,520 · In-Store × Kitchen 401,140 ·
  In-Store × Stationery 62,160. All 12 cells sum to PKR 7,715,820.
- Electronics monthly, H1 2026: Jan 435,250 · Feb 517,800 ·
  Mar 541,000 · Apr 611,750 · May 671,800 · Jun 782,350
  (June is 44.98% of June's revenue).
- Customers, H1 2026: 251 active of 300. Average revenue per
  active customer PKR 30,740.32; median PKR 25,500; top customer
  CUST-045 PKR 135,480; top 10 customers PKR 1,022,570 (13.25%
  of the half). 49 customers ordered nothing in the half.
- Selected categories (Electronics + Furniture): PKR 5,649,930
  (73.23% of the half). Electronics 63.01% of selected,
  Furniture 36.99% of selected.
- Running total, H1 2026: Jan 962,950 · Feb 1,932,330 ·
  Mar 2,921,940 · Apr 4,445,950 · May 5,976,640 · Jun 7,715,820
  (same numbers as Mini #28's YTD).
- Prior-year months, H1 2025: Jan 836,550 · Feb 795,100 ·
  Mar 845,850 · Apr 903,650 · May 828,900 · Jun 1,000,280.
- M10 broken vs correct: without CALCULATE PKR 1,936,670,820
  (251 × 7,715,820); with CALCULATE PKR 7,715,820; ratio 251.00×.

## Known quirks

- **SAMPLE data only.** The store, the sales, the customers and
  the targets are invented to teach the measures.
- **The story is planted, not found.** Real business stories are
  messier — the promo effect, the weak category and the strong
  channel would overlap and need untangling. This pack plants
  each thread cleanly so the measure, not the untangling, is what
  gets practised.
- **The discount lives on the order, not the line.** A real shop
  discounts some lines and not others; here the whole order
  shares one discount, which is what makes the net-revenue
  arithmetic clean enough to check by hand — and why the pack's
  DAX uses one calculated column (`[Net Revenue]`) instead of
  repeating the discount logic in ten measures.
- **Targets are a plan, set before the orders.** In a real shop
  targets come from the budget meeting; here they come from a
  growth formula in `src/generate_data.py`, fixed before any
  order was generated, so the variance is honest.
- **M09's selection is fixed in SQL, live in Power BI.** The SQL
  cross-check hard-codes the guide's demo selection
  (Electronics + Furniture) so the numbers can be verified; in
  Power BI the same measure follows whatever the reader's slicer
  selects.
- **M07's year is relative to the visual.** The DAX takes the
  visual's own year minus one, so it returns 2025 only when the
  visual is filtered to 2026. The SQL cross-check fixes the pair
  2026 → 2025 for the same reason M09 fixes its selection: so
  the numbers can be verified.
- **49 customers ordered nothing in the half.** VALUES (
  customers[customer_code] ) in M05/M10 returns only the 251
  customers who ordered in Jan–Jun 2026, because the
  relationships filter the customer table to the current filter
  context. A SUMX over ALL ( customers ) instead would iterate
  all 300 — and the broken version would be 300 × the total,
  not 251 ×.
