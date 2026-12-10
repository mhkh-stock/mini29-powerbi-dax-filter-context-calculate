-- m07 — Prior Year Revenue, Date Filter: CALCULATE + date filter
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: "the same period last year" — reached by overriding
-- the YEAR filter directly, instead of hiding the shift inside
-- a time-intelligence function. CALCULATE ( [Total Revenue],
-- 'Date'[Year] = MAX ( 'Date'[Year] ) - 1 ): the year comes
-- from the filter context itself, so in a monthly visual the
-- Month filter stays put — June 2026 shows June 2025's
-- PKR 1,000,280, and the half shows Jan–Jun 2025's
-- PKR 5,210,330. This is the same answer Mini #28's M04 gives
-- with SAMEPERIODLASTYEAR — two routes to one number.
--
-- DAX (dax/filter_context_calculate.dax, M07):
--   Prior Year Revenue (Date Filter) =
--   CALCULATE ( [Total Revenue],
--               'Date'[Year] = MAX ( 'Date'[Year] ) - 1 )
--
-- PERIOD: Jan–Jun 2026, one row per month, with the same month
-- in 2025 beside it.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: June 2026 prior-year month = PKR 1,000,280;
-- prior half total = PKR 5,210,330 (H1 2026 is +48.09% on it).
-- COMMON MISTAKE: 'Date'[Year] = 2025 — a hard-coded year that
-- silently goes stale every January. And forgetting the visual
-- also filters the month: with no month on the visual this
-- measure returns the whole of 2025, PKR 10,831,570, and the
-- YoY comparison reads -28.77% instead of +48.09%.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2025-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
)
SELECT
    cur.month AS month,
    cur.net_pkr AS net_pkr,
    pri.net_pkr AS prior_year_net_pkr
FROM monthly AS cur
JOIN monthly AS pri
  ON pri.month = '2025-' || substr(cur.month, 6, 2)
WHERE cur.month >= '2026-01'
  AND cur.month <= '2026-06'
ORDER BY cur.month;
