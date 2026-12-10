-- m03 — Electronics Revenue: one category via CALCULATE filter
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: one slice of the business deserves its own named
-- number — a KPI card for Electronics that works wherever it is
-- placed, with no slicer the reader must remember to set.
-- CALCULATE adds the filter products[category] = "Electronics"
-- on top of whatever filter context already exists, so the
-- measure returns Electronics' revenue for the current month,
-- quarter or half. Half total: PKR 3,559,950 (46.14% of the
-- half); June alone: PKR 782,350.
--
-- DAX (dax/filter_context_calculate.dax, M03):
--   Electronics Revenue =
--   CALCULATE ( [Total Revenue],
--               products[category] = "Electronics" )
-- A plain filter argument is the idiomatic form; FILTER is for
-- conditions a plain argument cannot express.
--
-- PERIOD: Jan–Jun 2026, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: half total PKR 3,559,950; June PKR 782,350.
-- COMMON MISTAKE: FILTER ( products, products[category] =
-- "Electronics" ) wrapped in CALCULATE when a plain filter
-- argument does the same thing — slower, and inside an iterator
-- it changes which rows are visible in ways that surprise
-- beginners.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        p.category AS category,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_code = i.product_code
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT
        month,
        SUM(net_pkr) AS month_net_pkr,
        SUM(CASE WHEN category = 'Electronics' THEN net_pkr
                 ELSE 0 END) AS electronics_revenue_pkr
    FROM mart
    GROUP BY month
)
SELECT
    month,
    month_net_pkr,
    electronics_revenue_pkr,
    ROUND(electronics_revenue_pkr * 100.0 / month_net_pkr, 2)
        AS electronics_share_of_month_pct
FROM monthly
ORDER BY month;
