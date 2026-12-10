-- m01 — Revenue All Months: CALCULATE + filter override
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: in a monthly visual, every measure normally answers
-- for one month. What if the question is "and what is the whole
-- half, on every row"? CALCULATE with ALL('Date'[Month]) throws
-- away the month filter the visual puts on, keeps everything
-- else (the Jan–Jun 2026 slicer), and returns the half total on
-- every row: PKR 7,715,820, six times.
--
-- DAX (dax/filter_context_calculate.dax, M01):
--   Revenue All Months =
--   CALCULATE ( [Total Revenue], ALL ( 'Date'[Month] ) )
-- ALL on the Month column only: ALL ( 'Date' ) would also drop
-- the Jan–Jun 2026 slicer and return the full 18-month total
-- PKR 18,547,390. Override exactly the filter you mean.
--
-- PERIOD: Jan–Jun 2026, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: revenue_all_months_pkr = 7,715,820 on every row.
-- COMMON MISTAKE: ALL ( 'Date' ) instead of ALL ( 'Date'[Month] )
-- — the slicer goes with it, and the measure answers for the
-- whole 18 months instead of the half.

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
    SUM(net_pkr) OVER () AS revenue_all_months_pkr
FROM monthly
ORDER BY month;
