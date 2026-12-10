"""Regenerate the SAMPLE data for Mini #29 — Power BI DAX
Filter Context & CALCULATE Pack.

Writes the CLEAN, typed dataset for the fictional "Noor
Electronics" shop — byte-identical to Mini #26's data (same shop,
same products, same prices, same seed 20261126), because this pack
is the filter-context companion to Mini #26 and Mini #28: same
monthly series, so every number here agrees with Mini #26 and
Mini #28 and the three packs cross-check each other. Do NOT change the seed or the
menus — a different series would break that agreement.

Headline period: Jan–Jun 2026 (the "current half"). Every headline
measure is computed on that half unless its definition says
otherwise (M07 compares it with Jan–Jun 2025; M01/M08 read the
whole half from inside a monthly visual; M05 iterates the 251
customers who ordered in the half). The pack still ships the full
18 months, so the prior-year comparison (M07) and the full-period
reconciliation (PKR 18,547,390) are real, not invented.

Planted story material (all discoverable from the data by query,
never asserted without one):

- A discount-driven volume spike: Apr–May 2026 runs an "Eid sale"
  promo (most orders 20–30% off). Order volume rises about 70% on
  Q1 (345 orders in Q2 vs 205 in Q1; about 120 a month in April–May
  vs about 68 a month in Q1), net revenue jumps — but the discount
  bill eats the margin, so the promo months beat their revenue
  targets while margin falls (same shop, same story as Mini #25).
- One weak category: Stationery has a single product (Notebook
  Set, PKR 1,200), so its revenue share is a small single digit.
- One strong channel: Online is the largest channel by net
  revenue and by orders.
- A bigger customer base than Mini #25's 60: 300 customers, so the
  repeat-customer rate (M09) is a real number (about half the
  customers who ordered in the half ordered more than once),
  instead of 100% by construction.
- Monthly revenue targets (targets table): set from a planned
  growth path BEFORE the orders were generated — the way a real
  shop sets a budget. Actuals land near them, sometimes above,
  sometimes below, so the target-variance measure (M10) has
  something honest to say.

Everything is deterministic: random.Random(20261126). Re-running
produces byte-identical files. No network.

Run: python3 src/generate_data.py [--out-dir DIR]
"""

import argparse
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

SEED = 20261126

# ------------------------------------------------------------------
# products: (product_code, name, category, unit_price_pkr,
#            unit_cost_pkr). Same catalogue as Minis #1/#23/#24/#25.
# ------------------------------------------------------------------
PRODUCTS = [
    ("PRD-01", "Wireless Mouse", "Electronics", 2500, 1400),
    ("PRD-02", "Mechanical Keyboard", "Electronics", 8500, 5200),
    ("PRD-03", "Laptop Stand", "Electronics", 4500, 2700),
    ("PRD-04", "Office Chair", "Furniture", 18000, 11500),
    ("PRD-05", "Desk Lamp", "Furniture", 4200, 2400),
    ("PRD-06", "Notebook Set", "Stationery", 1200, 650),
    ("PRD-07", "Ceramic Mug Set", "Kitchen", 3200, 1800),
    ("PRD-08", "Dinner Set 24pc", "Kitchen", 14500, 9200),
    ("PRD-09", "Bluetooth Speaker", "Electronics", 6500, 3900),
]

# Sales weights per product (must sum to 1.0). Stationery's only
# product sells often but cheaply, so it stays the weak category.
PRODUCT_WEIGHTS = [0.16, 0.12, 0.11, 0.08, 0.12, 0.14, 0.11, 0.07, 0.09]

# ------------------------------------------------------------------
# customers: 300 fictional customers across 12 Pakistani cities,
# built from first/last-name parts so every name is unique.
# ------------------------------------------------------------------
FIRST_NAMES = [
    "Ayesha", "Bilal", "Fatima", "Hassan", "Zainab", "Usman",
    "Maryam", "Ali", "Sara", "Omar", "Hina", "Danish",
    "Sana", "Ahmed", "Nadia", "Fahad", "Rabia", "Kashif",
    "Amna", "Tariq", "Mahnoor", "Zeeshan", "Iqra", "Shahid",
    "Sadia", "Noman", "Amina", "Waqas", "Hira", "Salman",
]
LAST_NAMES = [
    "Khan", "Ahmed", "Noor", "Raza", "Ali", "Tariq",
    "Siddiqui", "Nawaz", "Malik", "Farooq", "Shah", "Iqbal",
    "Mirza", "Hussain", "Anwar", "Mehmood", "Saleem", "Aziz",
    "Asif", "Haider", "Batool", "Parveen", "Akhtar", "Yousuf",
    "Ahmad", "Fatima", "Butt", "Javed", "Naz", "Sheikh",
]
CITIES = [
    "Lahore", "Karachi", "Islamabad", "Rawalpindi", "Peshawar",
    "Multan", "Faisalabad", "Quetta", "Hyderabad", "Sialkot",
    "Gujranwala", "Bahawalpur",
]
# Lahore is the biggest city in the base; the rest share evenly.
CITY_WEIGHTS = [0.22, 0.16, 0.10, 0.08, 0.07, 0.06, 0.06, 0.04,
                0.05, 0.05, 0.06, 0.05]
N_CUSTOMERS = 300

# Orders per month. 2025 is a steady year with a December bump;
# 2026 H1 repeats Mini #25's counts (the Apr–May promo lifts
# monthly volume about 70% on Q1).
ORDERS_PER_MONTH = {
    "2025-01": 48, "2025-02": 52, "2025-03": 50, "2025-04": 55,
    "2025-05": 58, "2025-06": 54, "2025-07": 52, "2025-08": 56,
    "2025-09": 53, "2025-10": 57, "2025-11": 60, "2025-12": 68,
    "2026-01": 65, "2026-02": 72, "2026-03": 68, "2026-04": 118,
    "2026-05": 122, "2026-06": 105,
}
DAYS_IN_MONTH = {
    "2025-01": 31, "2025-02": 28, "2025-03": 31, "2025-04": 30,
    "2025-05": 31, "2025-06": 30, "2025-07": 31, "2025-08": 31,
    "2025-09": 30, "2025-10": 31, "2025-11": 30, "2025-12": 31,
    "2026-01": 31, "2026-02": 28, "2026-03": 31, "2026-04": 30,
    "2026-05": 31, "2026-06": 30,
}

CHANNELS = ["Online", "Phone", "In-Store"]
CHANNEL_WEIGHTS = [0.40, 0.32, 0.28]  # Online is the strong channel.

# Discount menu per period: (discount, weight).
# 2025 is mostly full price; Apr–May 2026 is the Eid-sale promo.
DISCOUNT_MENU = {
    "2025": [(0.00, 0.80), (0.10, 0.20)],
    "Q1": [(0.00, 0.85), (0.10, 0.15)],
    "PROMO": [(0.00, 0.35), (0.20, 0.40), (0.30, 0.25)],
    "JUN": [(0.00, 0.70), (0.10, 0.20), (0.20, 0.10)],
}

LINES_PER_ORDER = [1, 2, 3]
LINES_WEIGHTS = [0.35, 0.45, 0.20]
QUANTITIES = [1, 2, 3]
QUANTITY_WEIGHTS = [0.60, 0.30, 0.10]

# Monthly revenue targets (PKR), set from a planned growth path
# BEFORE the orders were generated — the way a real shop sets a
# budget. 2025 targets grow ~3.5% a month off a 750,000 base;
# 2026 targets step up with the bigger half and peak in the promo
# month. Actuals land near them, some months above, some below.
TARGETS = {
    "2025-01": 750000, "2025-02": 776000, "2025-03": 803000,
    "2025-04": 831000, "2025-05": 860000, "2025-06": 890000,
    "2025-07": 921000, "2025-08": 953000, "2025-09": 987000,
    "2025-10": 1021000, "2025-11": 1057000, "2025-12": 1094000,
    "2026-01": 1050000, "2026-02": 1150000, "2026-03": 1200000,
    "2026-04": 1350000, "2026-05": 1600000, "2026-06": 1500000,
}


def pick(rng, values, weights):
    return rng.choices(values, weights=weights, k=1)[0]


def discount_for(rng, month):
    if month.startswith("2025"):
        menu = DISCOUNT_MENU["2025"]
    elif month in ("2026-01", "2026-02", "2026-03"):
        menu = DISCOUNT_MENU["Q1"]
    elif month in ("2026-04", "2026-05"):
        menu = DISCOUNT_MENU["PROMO"]
    else:
        menu = DISCOUNT_MENU["JUN"]
    return pick(rng, [d for d, _ in menu], [w for _, w in menu])


def main(out_dir=None):
    out = Path(out_dir) if out_dir else RAW
    rng = random.Random(SEED)

    # --- customers: unique first+last combos, weighted cities.
    combos = [(f, l) for f in FIRST_NAMES for l in LAST_NAMES]
    rng.shuffle(combos)
    customers = []
    for i in range(N_CUSTOMERS):
        first, last = combos[i]
        customers.append(
            (f"CUST-{i + 1:03d}", f"{first} {last}",
             pick(rng, CITIES, CITY_WEIGHTS)))

    # --- orders: random day in month, then sorted by date so the
    # order ids run in date order (readable, like a real extract).
    raw_orders = []
    for month, count in ORDERS_PER_MONTH.items():
        for _ in range(count):
            day = rng.randint(1, DAYS_IN_MONTH[month])
            raw_orders.append({
                "customer_code": f"CUST-{rng.randint(1, N_CUSTOMERS):03d}",
                "order_date": f"{month}-{day:02d}",
                "channel": pick(rng, CHANNELS, CHANNEL_WEIGHTS),
                "discount_pct": discount_for(rng, month),
            })
    raw_orders.sort(key=lambda o: o["order_date"])
    orders = []
    for i, o in enumerate(raw_orders, start=1):
        orders.append((i, o["customer_code"], o["order_date"],
                       o["channel"], o["discount_pct"]))

    # --- order lines: 1–3 lines per order, weighted products.
    items = []
    line_id = 0
    for order_id, _, _, _, _ in orders:
        for _ in range(pick(rng, LINES_PER_ORDER, LINES_WEIGHTS)):
            line_id += 1
            prod = pick(rng, PRODUCTS, PRODUCT_WEIGHTS)
            qty = pick(rng, QUANTITIES, QUANTITY_WEIGHTS)
            items.append((line_id, order_id, prod[0], qty, prod[3]))

    targets = [(f"{m}-01", t) for m, t in sorted(TARGETS.items())]

    def write_csv(path, header, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write_csv(out / "products_SAMPLE.csv",
              ["product_code", "name", "category", "unit_price_pkr",
               "unit_cost_pkr"], PRODUCTS)
    write_csv(out / "customers_SAMPLE.csv",
              ["customer_code", "name", "city"], customers)
    write_csv(out / "orders_SAMPLE.csv",
              ["order_id", "customer_code", "order_date", "channel",
               "discount_pct"], orders)
    write_csv(out / "order_items_SAMPLE.csv",
              ["line_id", "order_id", "product_code", "quantity",
               "unit_price_pkr"], items)
    write_csv(out / "targets_SAMPLE.csv",
              ["month", "target_revenue_pkr"], targets)

    gross = sum(q * p for _, _, _, q, p in items)
    print(f"wrote 5 files to {out}")
    print(f"customers={len(customers)} products={len(PRODUCTS)} "
          f"orders={len(orders)} lines={len(items)} "
          f"targets={len(targets)} gross_revenue=PKR {gross:,}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=None)
    main(ap.parse_args().out_dir)
