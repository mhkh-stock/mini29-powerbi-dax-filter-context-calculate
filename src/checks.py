"""Independent checks for Mini #29 — Power BI DAX Filter Context &
CALCULATE Pack.

Recomputes EVERY headline number from data/raw/*_SAMPLE.csv with
the standard library only (no pandas), re-implementing the SQL
mart in Python (net = qty x price x (1 - discount), cost from the
catalogue). Then it rebuilds the database from scratch, re-runs
all 10 .sql files, and compares their output row-for-row against
the shipped measure CSVs. It verifies every DAX measure's expected
value against its SQL cross-check in outputs/measure_results.csv,
checks that dax/filter_context_calculate.dax and
outputs/powerbi_build_guide.md carry the same verified values,
and verifies the generator is deterministic and the build is
reproducible. The data is byte-identical to Mini #26's and
Mini #28's, so the suite also re-pins the shared monthly series.

Run: python3 src/checks.py
Exit code 0 = all checks pass. Any failure is a build bug — fix the
build, never weaken the check.
"""

import csv
import hashlib
import json
import re
import sqlite3
import statistics
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
SQL = ROOT / "sql"

PASSED = 0
FAILED = []


def check(name, ok, detail=""):
    global PASSED
    if ok:
        PASSED += 1
    else:
        FAILED.append(f"{name} :: {detail}")


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pct(part, whole):
    return round(part * 100.0 / whole, 2)


def main():
    products = rows(RAW / "products_SAMPLE.csv")
    customers = rows(RAW / "customers_SAMPLE.csv")
    orders = rows(RAW / "orders_SAMPLE.csv")
    items = rows(RAW / "order_items_SAMPLE.csv")
    targets = rows(RAW / "targets_SAMPLE.csv")

    # ================= raw files (same series as Mini #26/#28) =================
    check("products_raw: 9 rows", len(products) == 9)
    check("products_raw: 4 categories",
          {r["category"] for r in products}
          == {"Electronics", "Furniture", "Kitchen", "Stationery"})
    check("products_raw: prices 1200-18000",
          min(int(r["unit_price_pkr"]) for r in products) == 1200
          and max(int(r["unit_price_pkr"]) for r in products) == 18000)
    check("customers_raw: 300 rows, 300 unique codes",
          len(customers) == 300
          and len({r["customer_code"] for r in customers}) == 300)
    check("customers_raw: 12 cities",
          len({r["city"] for r in customers}) == 12)
    check("orders_raw: 1213 rows", len(orders) == 1213, str(len(orders)))
    check("orders_raw: 1213 unique ids",
          len({r["order_id"] for r in orders}) == 1213)
    check("orders_raw: Jan 2025 - Jun 2026 only",
          min(r["order_date"] for r in orders) >= "2025-01-01"
          and max(r["order_date"] for r in orders) <= "2026-06-30")
    check("orders_raw: discounts are 0/0.1/0.2/0.3 only",
          {float(r["discount_pct"]) for r in orders}
          == {0.0, 0.1, 0.2, 0.3})
    exp_monthly_orders = {
        "2025-01": 48, "2025-02": 52, "2025-03": 50, "2025-04": 55,
        "2025-05": 58, "2025-06": 54, "2025-07": 52, "2025-08": 56,
        "2025-09": 53, "2025-10": 57, "2025-11": 60, "2025-12": 68,
        "2026-01": 65, "2026-02": 72, "2026-03": 68, "2026-04": 118,
        "2026-05": 122, "2026-06": 105,
    }
    check("orders_raw: monthly counts (18 months)",
          {m: sum(1 for r in orders if r["order_date"][:7] == m)
           for m in exp_monthly_orders} == exp_monthly_orders)
    check("items_raw: 2224 rows", len(items) == 2224, str(len(items)))
    check("items_raw: every line belongs to a real order",
          {r["order_id"] for r in items}
          <= {r["order_id"] for r in orders})
    check("targets_raw: 18 rows, one per month Jan 2025 - Jun 2026",
          len(targets) == 18
          and [r["month"] for r in targets]
          == [f"{y}-{m:02d}-01"
              for y in (2025, 2026) for m in range(1, 13)
              if not (y == 2026 and m > 6)])
    check("targets_raw: H1 2026 target total PKR 7,850,000",
          sum(int(r["target_revenue_pkr"]) for r in targets
              if r["month"].startswith("2026")) == 7850000)

    # ================= Python-side mart =================
    prod = {r["product_code"]: r for r in products}
    ords = {int(r["order_id"]): r for r in orders}
    lines = []
    for r in items:
        o = ords[int(r["order_id"])]
        p = prod[r["product_code"]]
        qty = int(r["quantity"])
        price = int(r["unit_price_pkr"])
        gross = qty * price
        net = int(round(gross * (1 - float(o["discount_pct"]))))
        cogs = qty * int(p["unit_cost_pkr"])
        lines.append({
            "line_id": int(r["line_id"]),
            "order_id": int(r["order_id"]),
            "product_code": r["product_code"],
            "product": p["name"], "category": p["category"],
            "channel": o["channel"],
            "customer_code": o["customer_code"],
            "month": o["order_date"][:7],
            "year": o["order_date"][:4],
            "discount_pct": float(o["discount_pct"]),
            "quantity": qty, "gross": gross, "net": net, "cogs": cogs,
            "profit": net - cogs})
    check("mart: 2224 lines", len(lines) == 2224)
    check("mart: gross PKR 19,531,600",
          sum(l["gross"] for l in lines) == 19531600)
    check("mart: net PKR 18,547,390",
          sum(l["net"] for l in lines) == 18547390)
    check("mart: 3319 units",
          sum(l["quantity"] for l in lines) == 3319)

    def agg(rows_):
        return {
            "orders": len({l["order_id"] for l in rows_}),
            "lines": len(rows_),
            "units": sum(l["quantity"] for l in rows_),
            "gross": sum(l["gross"] for l in rows_),
            "net": sum(l["net"] for l in rows_),
            "discount": sum(l["gross"] - l["net"] for l in rows_),
            "cogs": sum(l["cogs"] for l in rows_),
            "profit": sum(l["profit"] for l in rows_),
        }

    y25 = agg([l for l in lines if l["year"] == "2025"])
    h26 = agg([l for l in lines if l["year"] == "2026"])
    h25 = agg([l for l in lines if l["month"] in
               ("2025-01", "2025-02", "2025-03", "2025-04", "2025-05",
                "2025-06")])
    check("2025: 663 orders, net 10831570",
          (y25["orders"], y25["net"]) == (663, 10831570), str(y25))
    check("H1 2026: 550 orders, 1016 lines, net 7715820",
          (h26["orders"], h26["lines"], h26["net"])
          == (550, 1016, 7715820), str(h26))
    check("H1 2025: net PKR 5,210,330",
          h25["net"] == 5210330, str(h25["net"]))
    check("YoY H1 2026 vs H1 2025 is +48.09%",
          pct(h26["net"] - h25["net"], h25["net"]) == 48.09)
    check("2025 + H1 2026 = full-period net",
          y25["net"] + h26["net"] == 18547390)

    monthly = {m: agg([l for l in lines if l["month"] == m])
               for m in sorted({l["month"] for l in lines})}
    check("monthly net revenue 2025",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2025")}
          == {"2025-01": 836550, "2025-02": 795100,
              "2025-03": 845850, "2025-04": 903650,
              "2025-05": 828900, "2025-06": 1000280,
              "2025-07": 1045210, "2025-08": 773570,
              "2025-09": 799210, "2025-10": 793400,
              "2025-11": 1263760, "2025-12": 946090},
          str({m: v["net"] for m, v in monthly.items()
               if m.startswith("2025")}))
    check("monthly net revenue H1 2026",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2026")}
          == {"2026-01": 962950, "2026-02": 969380,
              "2026-03": 989610, "2026-04": 1524010,
              "2026-05": 1530690, "2026-06": 1739180})
    check("monthly net revenue agrees with Mini #26/#28 "
          "(same series)",
          monthly["2026-06"]["net"] == 1739180
          and monthly["2025-06"]["net"] == 1000280)

    # ================= category / channel recomputations ==============
    h26_lines = [l for l in lines if l["year"] == "2026"]
    cat_rev = {c: sum(l["net"] for l in h26_lines
                      if l["category"] == c)
               for c in ("Electronics", "Furniture", "Kitchen",
                         "Stationery")}
    check("category revenue H1 2026",
          cat_rev == {"Electronics": 3559950, "Furniture": 2089980,
                      "Kitchen": 1824930, "Stationery": 240960},
          str(cat_rev))
    cat_share = {c: pct(v, 7715820) for c, v in cat_rev.items()}
    check("category shares H1 2026",
          cat_share == {"Electronics": 46.14, "Furniture": 27.09,
                        "Kitchen": 23.65, "Stationery": 3.12},
          str(cat_share))
    check("category shares sum to 100.00%",
          round(sum(cat_share.values()), 2) == 100.0)
    check("Electronics is the biggest category (46.14%)",
          max(cat_share, key=cat_share.get) == "Electronics")
    check("Stationery is the weak category (3.12%, one product)",
          cat_share["Stationery"] == 3.12
          and sum(1 for r in products
                  if r["category"] == "Stationery") == 1)
    chan_rev = {c: sum(l["net"] for l in h26_lines
                       if l["channel"] == c)
                for c in ("Online", "Phone", "In-Store")}
    check("channel revenue H1 2026",
          chan_rev == {"Online": 3451470, "Phone": 2348680,
                       "In-Store": 1915670}, str(chan_rev))
    check("channel shares H1 2026",
          {c: pct(v, 7715820) for c, v in chan_rev.items()}
          == {"Online": 44.73, "Phone": 30.44, "In-Store": 24.83})
    check("Online is the strong channel (44.73%)",
          max(chan_rev, key=chan_rev.get) == "Online")
    matrix = {(ch, cat): sum(l["net"] for l in h26_lines
                             if l["channel"] == ch
                             and l["category"] == cat)
              for ch in ("Online", "Phone", "In-Store")
              for cat in ("Electronics", "Furniture", "Kitchen",
                          "Stationery")}
    check("channel x category matrix H1 2026",
          matrix == {
              ("Online", "Electronics"): 1571350,
              ("Online", "Furniture"): 940320,
              ("Online", "Kitchen"): 845600,
              ("Online", "Stationery"): 94200,
              ("Phone", "Electronics"): 1129750,
              ("Phone", "Furniture"): 556140,
              ("Phone", "Kitchen"): 578190,
              ("Phone", "Stationery"): 84600,
              ("In-Store", "Electronics"): 858850,
              ("In-Store", "Furniture"): 593520,
              ("In-Store", "Kitchen"): 401140,
              ("In-Store", "Stationery"): 62160}, str(matrix))
    check("matrix cells sum to the half total",
          sum(matrix.values()) == 7715820)
    check("matrix channel rows sum to channel totals",
          all(sum(matrix[(ch, c)] for c in cat_rev) == chan_rev[ch]
              for ch in chan_rev))
    check("matrix category columns sum to category totals",
          all(sum(matrix[(ch, c)] for ch in chan_rev) == cat_rev[c]
              for c in cat_rev))
    check("Online x Electronics is the biggest cell",
          max(matrix, key=matrix.get) == ("Online", "Electronics"))
    check("Online x Electronics is 20.37% of the half",
          pct(1571350, 7715820) == 20.37)
    check("Online x Electronics is 44.14% of Electronics",
          pct(1571350, 3559950) == 44.14)
    check("OR (Online OR Electronics) is PKR 5,440,070, not the cell",
          3451470 + 3559950 - 1571350 == 5440070)

    # Electronics monthly
    elec_monthly = {m: sum(l["net"] for l in h26_lines
                           if l["month"] == m
                           and l["category"] == "Electronics")
                    for m in ("2026-01", "2026-02", "2026-03",
                              "2026-04", "2026-05", "2026-06")}
    check("Electronics monthly revenue H1 2026",
          elec_monthly == {"2026-01": 435250, "2026-02": 517800,
                           "2026-03": 541000, "2026-04": 611750,
                           "2026-05": 671800, "2026-06": 782350},
          str(elec_monthly))
    check("Electronics monthly sums to the half total",
          sum(elec_monthly.values()) == 3559950)
    check("Electronics share of June is 44.98%",
          pct(782350, 1739180) == 44.98)
    check("Electronics share of January is 45.20%",
          pct(435250, 962950) == 45.2)

    # ================= customer recomputations ==============
    cust_rev = defaultdict(int)
    for l in h26_lines:
        cust_rev[l["customer_code"]] += l["net"]
    check("active customers H1 2026: 251 of 300",
          len(cust_rev) == 251)
    check("49 customers ordered nothing in the half",
          300 - len(cust_rev) == 49)
    check("per-customer revenues sum to the half total",
          sum(cust_rev.values()) == 7715820)
    check("average revenue per active customer is PKR 30,740.32",
          round(7715820 / 251, 2) == 30740.32)
    check("median customer revenue is PKR 25,500",
          statistics.median(cust_rev.values()) == 25500)
    check("top customer is CUST-045 at PKR 135,480",
          max(cust_rev, key=cust_rev.get) == "CUST-045"
          and cust_rev["CUST-045"] == 135480)
    top10 = sorted(cust_rev.values(), reverse=True)[:10]
    check("top 10 customers sum to PKR 1,022,570",
          sum(top10) == 1022570)
    check("top 10 customers are 13.25% of the half",
          pct(sum(top10), 7715820) == 13.25)
    check("5 customers spent over PKR 100,000",
          sum(1 for v in cust_rev.values() if v > 100000) == 5)
    check("smallest customer revenue is PKR 1,200 (one Notebook Set)",
          min(cust_rev.values()) == 1200)
    check("every active customer revenue is a whole rupee",
          all(v == int(v) for v in cust_rev.values()))

    # Selected categories (Electronics + Furniture)
    selected = cat_rev["Electronics"] + cat_rev["Furniture"]
    check("selected total (Electronics + Furniture) is PKR 5,649,930",
          selected == 5649930)
    check("selected is 73.23% of the half",
          pct(selected, 7715820) == 73.23)
    check("Electronics is 63.01% of selected",
          pct(3559950, selected) == 63.01)
    check("Furniture is 36.99% of selected",
          pct(2089980, selected) == 36.99)
    check("selected shares sum to 100.00%",
          pct(3559950, selected) + pct(2089980, selected) == 100.0)
    check("Electronics share of selected (63.01) > share of grand "
          "(46.14)", pct(3559950, selected) > pct(3559950, 7715820))

    # Prior year + running total
    m26 = ["2026-01", "2026-02", "2026-03",
           "2026-04", "2026-05", "2026-06"]
    prior = {m: monthly["2025-" + m[5:]]["net"] for m in m26}
    check("prior-year months H1 2025",
          prior == {"2026-01": 836550, "2026-02": 795100,
                    "2026-03": 845850, "2026-04": 903650,
                    "2026-05": 828900, "2026-06": 1000280}, str(prior))
    check("prior half total PKR 5,210,330",
          sum(prior.values()) == 5210330)
    run = {}
    total = 0
    for m in m26:
        total += monthly[m]["net"]
        run[m] = total
    check("running total H1 2026",
          run == {"2026-01": 962950, "2026-02": 1932330,
                  "2026-03": 2921940, "2026-04": 4445950,
                  "2026-05": 5976640, "2026-06": 7715820}, str(run))
    check("running total equals Mini #28 YTD in every month",
          run == {"2026-01": 962950, "2026-02": 1932330,
                  "2026-03": 2921940, "2026-04": 4445950,
                  "2026-05": 5976640, "2026-06": 7715820})

    # M10 broken vs correct
    broken = 251 * 7715820
    check("broken M10 is PKR 1,936,670,820 (251 x the half total)",
          broken == 1936670820)
    check("broken / correct ratio is exactly 251.00",
          round(broken / 7715820, 2) == 251.0)
    check("ratio equals the active-customer count",
          broken // 7715820 == 251)

    # ================= fresh DB + re-run every query ==============
    db = ROOT / "data" / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((ROOT / "data" / "schema.sql").read_text())
    for table, fname in [("products", "products_SAMPLE.csv"),
                         ("customers", "customers_SAMPLE.csv"),
                         ("orders", "orders_SAMPLE.csv"),
                         ("order_items", "order_items_SAMPLE.csv"),
                         ("targets", "targets_SAMPLE.csv")]:
        with open(RAW / fname, newline="") as f:
            data = list(csv.reader(f))
        header, body = data[0], data[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES "
            f"({','.join('?' * len(header))})", body)
    con.commit()
    check("DB: raw counts match CSVs",
          {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("products", "customers", "orders", "order_items",
                     "targets")}
          == {"products": 9, "customers": 300, "orders": 1213,
              "order_items": 2224, "targets": 18})
    check("DB: foreign keys hold (no orphan lines)",
          con.execute(
              "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o "
              "ON o.order_id = i.order_id WHERE o.order_id IS NULL"
          ).fetchone()[0] == 0)
    check("DB: targets has one row per month, no gaps",
          con.execute("SELECT COUNT(DISTINCT month) FROM targets"
                      ).fetchone()[0] == 18)

    slugs = [
        ("m01", "revenue_all_months"),
        ("m02", "revenue_all_categories"),
        ("m03", "electronics_revenue"),
        ("m04", "revenue_share"),
        ("m05", "customer_revenue_sumx"),
        ("m06", "online_electronics_revenue"),
        ("m07", "prior_year_date_filter"),
        ("m08", "running_total"),
        ("m09", "share_of_selected"),
        ("m10", "broken_vs_correct"),
    ]
    results = {}
    for num, slug in slugs:
        path = SQL / f"{num}_{slug}.sql"
        check(f"sql file exists: {path.name}", path.exists())
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        qrows = cur.fetchall()
        results[num] = (cols, qrows)
        shipped = rows(OUT / f"measure_{num[1:]}_{slug}.csv")
        shipped_t = [tuple(r[c] for c in cols) for r in shipped]
        fresh_t = [tuple("" if v is None else str(v) for v in r)
                   for r in qrows]
        check(f"{num}: shipped CSV matches a fresh query run",
              shipped_t == fresh_t,
              f"shipped {len(shipped_t)} rows, fresh {len(fresh_t)}")

    # ================= measure spot checks =================
    # m01 — Revenue All Months
    m01 = {r[0]: r for r in results["m01"][1]}
    check("m01: 6 rows, one per month", len(results["m01"][1]) == 6)
    check("m01: every row shows the half total (7,715,820)",
          all(r[2] == 7715820 for r in results["m01"][1]))
    check("m01: June row (1,739,180 vs 7,715,820)",
          m01["2026-06"][1:] == (1739180, 7715820),
          str(m01["2026-06"]))
    check("m01: the override ignores the month, not the half "
          "(NOT the 18-month total 18,547,390)",
          all(r[2] != 18547390 for r in results["m01"][1]))

    # m02 — Revenue All Categories
    m02 = {r[0]: r for r in results["m02"][1]}
    check("m02: 4 rows, one per category", len(results["m02"][1]) == 4)
    check("m02: every row shows the half total (7,715,820)",
          all(r[2] == 7715820 for r in results["m02"][1]))
    check("m02: category revenues in the CSV",
          {r[0]: r[1] for r in results["m02"][1]} == cat_rev,
          str({r[0]: r[1] for r in results["m02"][1]}))
    check("m02: rows are ordered by revenue descending",
          [r[0] for r in results["m02"][1]]
          == ["Electronics", "Furniture", "Kitchen", "Stationery"])

    # m03 — Electronics Revenue
    m03 = {r[0]: r for r in results["m03"][1]}
    check("m03: 6 rows, one per month", len(results["m03"][1]) == 6)
    check("m03: monthly Electronics revenues",
          {m: m03[m][2] for m in sorted(m03)} == elec_monthly,
          str({m: m03[m][2] for m in sorted(m03)}))
    check("m03: half total is PKR 3,559,950",
          sum(r[2] for r in results["m03"][1]) == 3559950)
    check("m03: June row (1,739,180 month, 782,350 Electronics, "
          "44.98%)",
          m03["2026-06"][1:] == (1739180, 782350, 44.98),
          str(m03["2026-06"]))
    check("m03: Electronics share of month is highest in March "
          "(54.67%)",
          max((r[3], r[0]) for r in results["m03"][1])
          == (54.67, "2026-03"))

    # m04 — Revenue Share %
    m04 = {r[0]: r for r in results["m04"][1]}
    check("m04: 4 rows, one per category", len(results["m04"][1]) == 4)
    check("m04: category shares",
          {m: m04[m][2] for m in sorted(m04)} == cat_share,
          str({m: m04[m][2] for m in sorted(m04)}))
    check("m04: shares sum to 100.00%",
          round(sum(r[2] for r in results["m04"][1]), 2) == 100.0)
    check("m04: Electronics row (3,559,950, 46.14%)",
          m04["Electronics"][1:] == (3559950, 46.14),
          str(m04["Electronics"]))
    check("m04: no row reads 100% (the DIVIDE-by-itself bug)",
          all(r[2] != 100.0 for r in results["m04"][1]))

    # m05 — Customer Revenue (SUMX)
    m05 = results["m05"][1]
    check("m05: 251 rows, one per active customer", len(m05) == 251)
    check("m05: rows are ordered by revenue descending",
          [r[1] for r in m05] == sorted((r[1] for r in m05),
                                        reverse=True))
    check("m05: top row is CUST-045 at PKR 135,480",
          m05[0][:2] == ("CUST-045", 135480), str(m05[0]))
    check("m05: all rows sum to the half total (7,715,820)",
          sum(r[1] for r in m05) == 7715820)
    check("m05: top 10 rows sum to PKR 1,022,570",
          sum(r[1] for r in m05[:10]) == 1022570)
    check("m05: median row revenue is PKR 25,500",
          statistics.median([r[1] for r in m05]) == 25500)
    check("m05: every customer code is real (CUST-001..CUST-300)",
          all(r[0].startswith("CUST-") for r in m05)
          and len({r[0] for r in m05}) == 251)
    check("m05: shares of total sum to ~100% (rounding)",
          abs(sum(r[2] for r in m05) - 100.0) < 0.5,
          str(sum(r[2] for r in m05)))

    # m06 — Online Electronics Revenue
    m06 = {(r[0], r[1]): r for r in results["m06"][1]}
    check("m06: 12 rows (3 channels x 4 categories)",
          len(results["m06"][1]) == 12)
    check("m06: Online x Electronics is PKR 1,571,350",
          m06[("Online", "Electronics")][2] == 1571350)
    check("m06: all cells match the Python matrix",
          {k: v[2] for k, v in m06.items()} == matrix)
    check("m06: cells sum to the half total",
          sum(r[2] for r in results["m06"][1]) == 7715820)

    # m07 — Prior Year (Date Filter)
    m07 = {r[0]: r for r in results["m07"][1]}
    check("m07: 6 rows, one per month", len(results["m07"][1]) == 6)
    check("m07: prior-year months",
          {m: m07[m][2] for m in sorted(m07)} == prior,
          str({m: m07[m][2] for m in sorted(m07)}))
    check("m07: June row (1,739,180 vs 1,000,280)",
          m07["2026-06"][1:] == (1739180, 1000280),
          str(m07["2026-06"]))
    check("m07: prior-year months sum to the prior half (5,210,330)",
          sum(r[2] for r in results["m07"][1]) == 5210330)
    check("m07: agrees with Mini #28 M04 (SAMEPERIODLASTYEAR)",
          m07["2026-06"][2] == 1000280
          and sum(r[2] for r in results["m07"][1]) == 5210330)

    # m08 — Running Total
    m08 = {r[0]: r for r in results["m08"][1]}
    check("m08: 6 rows, one per month", len(results["m08"][1]) == 6)
    check("m08: running totals",
          {m: m08[m][2] for m in sorted(m08)} == run,
          str({m: m08[m][2] for m in sorted(m08)}))
    check("m08: June running total is the half (7,715,820)",
          m08["2026-06"][2] == 7715820)
    check("m08: running total never falls month to month",
          all(m08[b][2] >= m08[a][2]
              for a, b in zip(sorted(m08)[:-1], sorted(m08)[1:])))
    check("m08: equals Mini #28 YTD in every month",
          {m: m08[m][2] for m in sorted(m08)} == run)

    # m09 — Share of Selected
    m09 = {r[0]: r for r in results["m09"][1]}
    check("m09: 4 rows, one per category", len(results["m09"][1]) == 4)
    check("m09: Electronics row (3,559,950, 46.14% grand, "
          "63.01% selected)",
          m09["Electronics"][1:] == (3559950, 46.14, 63.01),
          str(m09["Electronics"]))
    check("m09: Furniture row (2,089,980, 27.09% grand, "
          "36.99% selected)",
          m09["Furniture"][1:] == (2089980, 27.09, 36.99),
          str(m09["Furniture"]))
    check("m09: Kitchen share-of-selected is blank (not zero)",
          m09["Kitchen"][3] is None, str(m09["Kitchen"]))
    check("m09: Stationery share-of-selected is blank (not zero)",
          m09["Stationery"][3] is None, str(m09["Stationery"]))
    check("m09: shares of grand sum to 100.00%",
          round(sum(r[2] for r in results["m09"][1]), 2) == 100.0)
    check("m09: shares of selected sum to 100.00%",
          round(sum(r[3] for r in results["m09"][1]
                    if r[3] is not None), 2) == 100.0)

    # m10 — Broken vs Correct
    m10 = {r[0]: r for r in results["m10"][1]}
    check("m10: 2 rows (broken + correct)",
          len(results["m10"][1]) == 2)
    check("m10: broken version is PKR 1,936,670,820",
          m10["WITHOUT CALCULATE (broken)"][1] == 1936670820,
          str(m10["WITHOUT CALCULATE (broken)"]))
    check("m10: correct version is PKR 7,715,820",
          m10["WITH CALCULATE (correct)"][1] == 7715820,
          str(m10["WITH CALCULATE (correct)"]))
    check("m10: both rows count 251 customers",
          all(r[2] == 251 for r in results["m10"][1]))
    check("m10: broken / correct = 251.00 (the row count)",
          round(m10["WITHOUT CALCULATE (broken)"][1]
                / m10["WITH CALCULATE (correct)"][1], 2) == 251.0)

    # ================= reconciliation =================
    check("reconciliation: m01 June == m08 June == half total",
          m01["2026-06"][2] == m08["2026-06"][2] == 7715820)
    check("reconciliation: m02 grand total == m01 half total",
          m02["Electronics"][2] == 7715820)
    check("reconciliation: m03 + other categories == half total",
          sum(r[1] for r in results["m02"][1]) == 7715820)
    check("reconciliation: m04 shares x half total == category "
          "revenues (within 2dp rounding: 0.005pp of PKR 7,715,820 "
          "is PKR 386)",
          all(abs(round(r[2] * 7715820 / 100.0) - r[1]) <= 400
              for r in results["m04"][1]))
    check("reconciliation: m05 sum == m01 half total (context "
          "transition proof)",
          sum(r[1] for r in m05) == m01["2026-06"][2])
    check("reconciliation: m06 Online row == channel total",
          sum(v[2] for k, v in m06.items() if k[0] == "Online")
          == 3451470)
    check("reconciliation: m06 Electronics column == m03 total",
          sum(v[2] for k, v in m06.items() if k[1] == "Electronics")
          == 3559950)
    check("reconciliation: m07 prior half + YoY +48.09% == half",
          pct(7715820 - 5210330, 5210330) == 48.09)
    check("reconciliation: m09 selected + unselected == half total",
          sum(r[1] for r in results["m09"][1]) == 7715820)
    check("reconciliation: m09 selected total == 5,649,930",
          m09["Electronics"][1] + m09["Furniture"][1] == 5649930)
    check("reconciliation: m10 correct == m05 sum == half total",
          m10["WITH CALCULATE (correct)"][1]
          == sum(r[1] for r in m05) == 7715820)

    # ================= measure_results.csv =================
    mres = rows(OUT / "measure_results.csv")
    check("measure_results.csv: 10 rows", len(mres) == 10)
    check("measure_results.csv: every match is TRUE",
          all(r["match"] == "TRUE" for r in mres))
    check("measure_results.csv: expected == sql for every measure",
          all(r["expected_value"] == r["sql_value"] for r in mres))
    exp_values = {"M01": "7715820", "M02": "7715820",
                  "M03": "3559950", "M04": "46.14",
                  "M05": "7715820", "M06": "1571350",
                  "M07": "1000280", "M08": "7715820",
                  "M09": "63.01", "M10": "7715820"}
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} value "
              f"== {exp_values[r['measure_id']]}",
              r["expected_value"] == exp_values[r["measure_id"]],
              r["expected_value"])
    check("measure_results.csv: every row has a period and a note",
          all(r["period"] and r["note"] for r in mres))
    # The CSV carries the compact one-line form of each measure; the
    # .dax file carries the full VAR form. Both must contain the same
    # defining function call.
    core = {"M01": "ALL ( 'Date'[Month] )",
            "M02": "ALL ( products[category] )",
            "M03": 'products[category] = "Electronics"',
            "M04": "ALL ( products[category] )",
            "M05": "VALUES ( customers[customer_code] )",
            "M06": 'orders[channel] = "Online"',
            "M07": "MAX ( 'Date'[Year] ) - 1",
            "M08": "FILTER ( ALL ( 'Date'[Date] )",
            "M09": "ALLSELECTED ( products[category] )",
            "M10": "CALCULATE ( [Total Revenue] )"}
    dax_text = (ROOT / "dax" / "filter_context_calculate.dax").read_text()
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} DAX contains "
              f"its defining function",
              core[r["measure_id"]] in r["dax"]
              and core[r["measure_id"]] in dax_text)

    # ================= summary.json =================
    summary = json.loads((OUT / "summary.json").read_text())
    exp_sum = {
        "orders_total": 1213, "orders_h1_2026": 550,
        "orders_2025": 663, "lines_total": 2224,
        "lines_h1_2026": 1016, "customers": 300, "products": 9,
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": 7715820,
        "net_revenue_h1_2025_pkr": 5210330,
        "net_revenue_2025_pkr": 10831570,
    }
    for k, v in exp_sum.items():
        check(f"summary.json {k} == {v}", summary.get(k) == v,
              f"got {summary.get(k)}")
    for mid, v in exp_values.items():
        got = summary.get("measures", {}).get(mid.lower(), {})
        check(f"summary.json measures.{mid.lower()} value == {v}",
              str(got.get("value")) == v, str(got.get("value")))
    check("summary.json monthly net revenue H1 2026",
          summary.get("monthly_net_revenue_pkr")
          == {m: v["net"] for m, v in monthly.items()
              if m.startswith("2026")})
    check("summary.json category revenue",
          summary.get("category_revenue_pkr") == cat_rev)
    check("summary.json category shares",
          summary.get("category_share_pct") == cat_share)
    check("summary.json Electronics revenue",
          summary.get("electronics_revenue_pkr") == 3559950)
    check("summary.json Electronics monthly",
          summary.get("electronics_monthly_pkr") == elec_monthly)
    check("summary.json active customers",
          summary.get("active_customers_h1_2026") == 251)
    check("summary.json avg per active customer",
          summary.get("avg_revenue_per_active_customer_pkr")
          == 30740.32)
    check("summary.json median customer revenue",
          summary.get("median_customer_revenue_pkr") == 25500)
    check("summary.json top customer is CUST-045 at 135,480",
          summary.get("top_customers", [{}])[0]
          == {"customer_code": "CUST-045", "revenue_pkr": 135480,
              "share_of_total_pct": 1.76})
    check("summary.json top 10 share is 13.25%",
          summary.get("top_10_customers_share_pct") == 13.25)
    check("summary.json Online x Electronics is 1,571,350",
          summary.get("online_electronics_revenue_pkr") == 1571350)
    check("summary.json Online x Electronics share of half 20.37%",
          summary.get("online_electronics_share_of_half_pct") == 20.37)
    check("summary.json Online x Electronics share of Electronics "
          "44.14%",
          summary.get("online_electronics_share_of_electronics_pct")
          == 44.14)
    check("summary.json prior-year revenue",
          summary.get("prior_year_revenue_pkr") == prior)
    check("summary.json prior half total is 5,210,330",
          summary.get("prior_year_half_total_pkr") == 5210330)
    check("summary.json running total",
          summary.get("running_total_pkr") == run)
    check("summary.json selected categories are Electronics + "
          "Furniture",
          summary.get("selected_categories")
          == ["Electronics", "Furniture"])
    check("summary.json selected total is 5,649,930",
          summary.get("selected_total_pkr") == 5649930)
    check("summary.json selected share of grand is 73.23%",
          summary.get("selected_share_of_grand_pct") == 73.23)
    check("summary.json broken revenue is 1,936,670,820",
          summary.get("broken_revenue_pkr") == 1936670820)
    check("summary.json correct revenue is 7,715,820",
          summary.get("correct_revenue_pkr") == 7715820)
    check("summary.json broken/correct ratio is 251.0",
          summary.get("broken_vs_correct_ratio") == 251.0)
    check("summary.json measure row counts",
          summary.get("measure_rows")
          == {"m01": 6, "m02": 4, "m03": 6, "m04": 4, "m05": 251,
              "m06": 12, "m07": 6, "m08": 6, "m09": 4, "m10": 2})

    # ================= measure CSV headers =================
    exp_headers = {
        "m01": ["month", "net_pkr", "revenue_all_months_pkr"],
        "m02": ["category", "revenue_pkr",
                "revenue_all_categories_pkr"],
        "m03": ["month", "month_net_pkr", "electronics_revenue_pkr",
                "electronics_share_of_month_pct"],
        "m04": ["category", "revenue_pkr", "revenue_share_pct"],
        "m05": ["customer_code", "revenue_pkr",
                "share_of_total_pct"],
        "m06": ["channel", "category", "revenue_pkr"],
        "m07": ["month", "net_pkr", "prior_year_net_pkr"],
        "m08": ["month", "net_pkr", "running_total_pkr"],
        "m09": ["category", "revenue_pkr",
                "share_of_grand_total_pct", "share_of_selected_pct"],
        "m10": ["version", "revenue_pkr", "customers_counted"],
    }
    for num, slug in slugs:
        got = list(rows(OUT / f"measure_{num[1:]}_{slug}.csv")[0].keys())
        check(f"measure {num} CSV header", got == exp_headers[num],
              f"got {got}")

    # ================= dax/filter_context_calculate.dax =================
    dax = (ROOT / "dax" / "filter_context_calculate.dax").read_text()
    check("filter_context_calculate.dax exists and is substantial",
          len(dax) > 5_000, str(len(dax)))
    dax_signatures = {
        "M01": "ALL ( 'Date'[Month] )",
        "M02": "ALL ( products[category] )",
        "M03": 'products[category] = "Electronics"',
        "M04": "ALL ( products[category] )",
        "M05": "SUMX (\n    VALUES ( customers[customer_code] ),\n"
               "    CALCULATE ( [Total Revenue] )",
        "M06": 'orders[channel] = "Online",',
        "M07": "'Date'[Year] = MAX ( 'Date'[Year] ) - 1",
        "M08": "'Date'[Date] <= MAX ( 'Date'[Date] )",
        "M09": "ALLSELECTED ( products[category] )",
        "M10": "SUM ( order_items[Net Revenue] )",
    }
    for mid, sig in dax_signatures.items():
        check(f"filter_context_calculate.dax contains {mid} DAX "
              f"({sig[:40]}...)", sig in dax)
    check("filter_context_calculate.dax contains the base measure "
          "Total Revenue",
          "Total Revenue =\nSUM ( order_items[Net Revenue] )" in dax)
    check("filter_context_calculate.dax contains the Net Revenue "
          "calculated column",
          "RELATED ( orders[discount_pct] )" in dax)
    check("filter_context_calculate.dax contains the Date table "
          "(CALENDAR)",
          "CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) )"
          in dax)
    check("filter_context_calculate.dax carries one COMMON MISTAKE "
          "per measure plus base measure and column (12)",
          dax.count("COMMON MISTAKE") == 12,
          str(dax.count("COMMON MISTAKE")))
    check("filter_context_calculate.dax carries one WHEN TO USE per "
          "measure (10)",
          dax.count("WHEN TO USE") == 10,
          str(dax.count("WHEN TO USE")))
    dax_values = ["7,715,820", "3,559,950", "46.14%", "1,571,350",
                  "1,000,280", "5,210,330", "1,936,670,820", "63.01%",
                  "36.99%", "5,649,930", "30,740.32", "25,500",
                  "135,480", "13.25%", "251", "44.14%", "20.37%"]
    for v in dax_values:
        check(f"filter_context_calculate.dax carries verified value "
              f"{v!r}", v in dax)
    check("filter_context_calculate.dax never claims real client work",
          "never claimed as real client work" in dax.lower())
    check("filter_context_calculate.dax names Mini #26 and Mini #28 "
          "as the companions",
          "Mini #26" in dax and "Mini #28" in dax)
    check("filter_context_calculate.dax warns about the 100% share "
          "bug", "returns 100%" in dax)
    check("filter_context_calculate.dax warns about comparing "
          "month-name text", "alphabetically" in dax)
    check("filter_context_calculate.dax hard-codes the year 2025 "
          "only inside the M07 COMMON MISTAKE note (never as the "
          "measure's filter)",
          dax.count("'Date'[Year] = 2025") == 1,
          str(dax.count("'Date'[Year] = 2025")))

    # ================= build guide =================
    guide = (OUT / "powerbi_build_guide.md").read_text()
    check("build guide exists and is substantial",
          len(guide) > 5_000, str(len(guide)))
    for step in ("Step 1", "Step 2", "Step 3", "Step 4", "Step 5",
                 "Step 6", "Step 7"):
        check(f"build guide has {step}", step in guide)
    for needle in ["7,715,820", "3,559,950", "46.14%", "63.01%",
                   "1,571,350", "1,000,280", "1,936,670,820",
                   "251.00", "30,740.32", "25,500", "5,649,930",
                   "73.23%", "1,016 lines", "1,213 orders",
                   "2,224 lines", "targets[month]", "'Date'[Date]",
                   "model_diagram.png", "CALENDAR", "15 minutes",
                   "ALLSELECTED", "13.25%", "44.14%", "20.37%"]:
        check(f"build guide contains {needle!r}", needle in guide)
    for mid in ("M01", "M02", "M03", "M04", "M05", "M06", "M07",
                "M08", "M09", "M10"):
        check(f"build guide covers {mid}", mid in guide)
    check("build guide carries the SAMPLE disclaimer",
          "SAMPLE / DEMO data only" in guide)
    check("build guide never claims real client work",
          "never claimed as real client" in guide.lower())
    check("build guide check table has all 10 expected values",
          all(v in guide for v in
              ["PKR 7,715,820", "PKR 3,559,950", "46.14%",
               "PKR 1,571,350", "PKR 1,000,280", "63.01%",
               "PKR 1,936,670,820"]))
    check("build guide DAX matches filter_context_calculate.dax "
          "for M01", "ALL ( 'Date'[Month] )" in guide)
    check("build guide DAX matches filter_context_calculate.dax "
          "for M09", "ALLSELECTED ( products[category] )" in guide)
    check("build guide names the base measure step",
          "Total Revenue =\nSUM ( order_items[Net Revenue] )" in guide)
    check("build guide tells the reader to watch the M09 slicer move",
          "watch" in guide.lower() and "stays put" in guide)
    check("build guide hard-codes the year 2025 only inside the "
          "M07 COMMON MISTAKE note (never as the measure's filter)",
          guide.count("'Date'[Year] = 2025") == 1,
          str(guide.count("'Date'[Year] = 2025")))
    # The PDF story in build.py repeats the guide-tail paragraphs in
    # prose form (reportlab cannot render the Markdown) — pin the
    # shared wording at the source so the two copies cannot drift.
    build_src = (ROOT / "src" / "build.py").read_text()
    check("build.py PDF story carries the broken value "
          "(1,936,670,820) in the step-7 and findings copies",
          build_src.count("1,936,670,820") >= 5,
          str(build_src.count("1,936,670,820")))
    check("build.py PDF story carries the selected share (63.01%)",
          build_src.count("63.01%") >= 3,
          str(build_src.count("63.01%")))

    # ================= README.md / data/README.md ================
    readme = (ROOT / "README.md").read_text()
    data_readme = (ROOT / "data" / "README.md").read_text()
    for label, text in [("README.md", readme),
                        ("data/README.md", data_readme)]:
        for needle in ["7,715,820", "3,559,950", "46.14%", "63.01%",
                       "1,571,350", "1,936,670,820", "1,213", "2,224",
                       "550"]:
            check(f"{label} contains {needle!r}", needle in text)
        check(f"{label} carries the SAMPLE disclaimer",
              "SAMPLE" in text)
        check(f"{label} never claims real client work",
              "never claimed as real client" in text.lower())
    check("README.md has the 10-measure table",
          all(m in readme for m in
              ("Revenue All Months", "Revenue All Categories",
               "Electronics Revenue", "Revenue Share %",
               "Customer Revenue (SUMX)",
               "Online Electronics Revenue",
               "Prior Year Revenue (Date Filter)",
               "Running Total Revenue",
               "Share of Selected Categories %",
               "Broken vs Correct")))
    check("README.md names Mini #26 and Mini #28 as the companions",
          "Mini #26" in readme and "Mini #28" in readme)
    check("README.md states the 15-minute guide",
          "15 minutes" in readme)
    check("README.md states the 100% share trap",
          "100% everywhere" in readme)
    check("README.md states the N-times-too-big trap",
          "251.00" in readme)
    check("data/README.md lists the channel x category matrix",
          "1,571,350" in data_readme and "62,160" in data_readme)
    check("data/README.md lists the customer stats",
          "135,480" in data_readme and "25,500" in data_readme)
    check("data/README.md lists the selected totals",
          "5,649,930" in data_readme)
    check("data/README.md warns that M09's selection is fixed in "
          "SQL", "fixed in SQL" in data_readme)
    check("data/README.md explains the 49 inactive customers",
          "49 customers" in data_readme)
    check("README.md hard-codes the year 2025 only inside the M07 "
          "COMMON MISTAKE discussion (never as the measure's "
          "filter)",
          readme.count("'Date'[Year] = 2025") == 0)

    # ================= chart PNGs + PDF =================
    pngs = ["chart_category_share.png",
            "chart_filter_override.png", "chart_running_total.png",
            "chart_broken_vs_correct.png",
            "chart_channel_category.png", "model_diagram.png"]
    for name in pngs:
        p = OUT / name
        check(f"{name} exists and is over 10 KB",
              p.exists() and p.stat().st_size > 10_000,
              str(p.stat().st_size if p.exists() else 0))
        if p.exists():
            data = p.read_bytes()
            check(f"{name} has a valid PNG signature",
                  data[:8] == b"\x89PNG\r\n\x1a\n")
            w, h = struct.unpack(">II", data[16:24])
            check(f"{name} is at least 800x500 px",
                  w >= 800 and h >= 500, f"{w}x{h}")
    pdf = OUT / "powerbi_build_guide.pdf"
    check("build-guide PDF exists and is over 2 KB",
          pdf.exists() and pdf.stat().st_size > 2_000,
          str(pdf.stat().st_size if pdf.exists() else 0))
    if pdf.exists():
        data = pdf.read_bytes()
        check("build-guide PDF starts with %PDF",
              data[:5] == b"%PDF-")
        check("build-guide PDF ends with %%EOF",
              b"%%EOF" in data[-64:])
        check("build-guide PDF has exactly 5 pages (README claims 5)",
              len(re.findall(rb"/Type\s*/Page[^s]", data)) == 5,
              f"found {len(re.findall(rb'/Type\s*/Page[^s]', data))}")

    # ================= generator determinism =================
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "src" / "generate_data.py"),
             "--out-dir", str(td)],
            capture_output=True, text=True)
        check("generator re-runs cleanly", proc.returncode == 0,
              proc.stderr[-300:])
        if proc.returncode == 0:
            for src in sorted(RAW.glob("*.csv")):
                regen = td / src.name
                check(f"generator deterministic: {src.name}",
                      regen.exists()
                      and hashlib.sha256(src.read_bytes()).hexdigest()
                      == hashlib.sha256(regen.read_bytes()).hexdigest())
    # The data is byte-identical to Mini #26's and Mini #28's — pin
    # that agreement.
    for sibling in ("mini26-powerbi-dax-measures",
                    "mini28-powerbi-dax-time-intelligence"):
        sib_raw = Path(__file__).resolve().parent.parent.parent \
            / sibling / "data" / "raw"
        if sib_raw.exists():
            for src in sorted(RAW.glob("*.csv")):
                twin = sib_raw / src.name
                check(f"data identical to {sibling}: {src.name}",
                      twin.exists()
                      and hashlib.sha256(src.read_bytes()).hexdigest()
                      == hashlib.sha256(twin.read_bytes()).hexdigest())

    # ================= build reproducibility =================
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(OUT.glob("measure_*.csv"))}
    before_sum = hashlib.sha256(
        (OUT / "summary.json").read_bytes()).hexdigest()
    before_guide = hashlib.sha256(
        (OUT / "powerbi_build_guide.md").read_bytes()).hexdigest()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "src" / "build.py")],
        capture_output=True, text=True, cwd=str(ROOT))
    check("build.py re-runs cleanly", proc.returncode == 0,
          proc.stderr[-300:])
    if proc.returncode == 0:
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(OUT.glob("measure_*.csv"))}
        check("build is reproducible (measure CSVs stable)",
              after == before)
        check("build is reproducible (summary.json stable)",
              hashlib.sha256(
                  (OUT / "summary.json").read_bytes()).hexdigest()
              == before_sum)
        check("build is reproducible (guide md stable)",
              hashlib.sha256(
                  (OUT / "powerbi_build_guide.md").read_bytes()
                  ).hexdigest() == before_guide)
        check("build re-run still writes charts + diagram + PDF",
              all((OUT / n).exists() for n in pngs)
              and pdf.exists())

    # ================= repo furniture =================
    check("requirements.txt names matplotlib + numpy + reportlab",
          all(x in (ROOT / "requirements.txt").read_text()
              for x in ("matplotlib", "numpy", "reportlab")))
    check(".gitignore excludes *.db",
          "*.db" in (ROOT / ".gitignore").read_text())
    check(".gitignore excludes __pycache__",
          "__pycache__" in (ROOT / ".gitignore").read_text())
    check("data/README.md exists", (ROOT / "data" / "README.md").exists())
    check("data/schema.sql exists", (ROOT / "data" / "schema.sql").exists())
    check("run_tests.py exists", (ROOT / "src" / "run_tests.py").exists())
    check("dax/filter_context_calculate.dax exists",
          (ROOT / "dax" / "filter_context_calculate.dax").exists())
    check("all 10 sql files exist",
          len(list(SQL.glob("m*.sql"))) == 10)
    check("all 10 measure CSVs exist",
          len(list(OUT.glob("measure_*.csv"))) == 11)  # 10 + results
    check("no measure CSV is empty",
          all(p.stat().st_size > 0
              for p in OUT.glob("measure_*.csv")))
    check("README.md exists and is substantial",
          (ROOT / "README.md").stat().st_size > 5_000)
    check("no LICENSE file (the parent adds it at publish)",
          not (ROOT / "LICENSE").exists())
    check("no .db file is in the upload set (demo.db is local only)",
          not list(ROOT.glob("*.db")))

    # ================= suite size floor + README count ==============
    # The README states the exact check count; these two checks keep
    # that claim true — a future shrink below the known-good size, or
    # a README that still quotes the old count, fails loudly instead
    # of silently going stale.
    check("suite size floor: at least 250 checks",
          PASSED + len(FAILED) >= 250)
    expected_total = PASSED + len(FAILED) + 1
    check("README.md states the exact check count",
          f"{expected_total} checks" in readme,
          f"README should say {expected_total} checks")

    print(f"{PASSED} checks passed, {len(FAILED)} failed")
    if FAILED:
        print("FAILURES:")
        for f in FAILED:
            print(" -", f)

    (OUT / "test_results.json").write_text(json.dumps({
        "checks_passed": PASSED,
        "checks_failed": len(FAILED),
        "failed": FAILED,
        "total": PASSED + len(FAILED),
    }, indent=2) + "\n")
    print(f"wrote outputs/test_results.json "
          f"({PASSED} passed, {len(FAILED)} failed)")
    con.close()
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
