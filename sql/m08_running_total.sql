-- m08 — Running Total Revenue: evaluation context, by hand
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: a running total that accumulates month by month —
-- the same numbers as Mini #28's YTD (TOTALYTD), built by hand
-- so the evaluation context is visible: CALCULATE (
-- [Total Revenue], FILTER ( ALL ( 'Date'[Date] ),
-- 'Date'[Date] <= MAX ( 'Date'[Date] ) ) ). For each month row,
-- MAX gives the row's own last day, FILTER keeps every date up
-- to and including it, CALCULATE sums those dates. June's
-- running total is the half: PKR 7,715,820.
--
-- DAX (dax/filter_context_calculate.dax, M08):
--   Running Total Revenue =
--   CALCULATE ( [Total Revenue],
--               FILTER ( ALL ( 'Date'[Date] ),
--                        'Date'[Date] <= MAX ( 'Date'[Date] ) ) )
-- The ALL opens the window to the whole half; the <= closes it
-- at the current month. Both halves are load-bearing.
--
-- PERIOD: Jan–Jun 2026, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: running total at June 2026 = PKR 7,715,820
-- (Jan 962,950 · Feb 1,932,330 · Mar 2,921,940 ·
-- Apr 4,445,950 · May 5,976,640 · Jun 7,715,820).
-- COMMON MISTAKE: the <= filter without the ALL — FILTER then
-- runs inside the row's own filter context, sees only that one
-- month, and the "running total" is just the month's revenue
-- again. And comparing the text 'Date'[Month] column instead
-- of the Date: text compares alphabetically, so "Feb" sorts
-- after "Apr" and the running total scrambles.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
)
SELECT
    month,
    net_pkr,
    SUM(net_pkr) OVER (ORDER BY month
                       ROWS BETWEEN UNBOUNDED PRECEDING
                                AND CURRENT ROW) AS running_total_pkr
FROM monthly
ORDER BY month;
