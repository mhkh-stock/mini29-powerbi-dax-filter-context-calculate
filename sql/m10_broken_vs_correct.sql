-- m10 — THE TEACHING CONTRAST: without CALCULATE vs with it
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: the same SUMX, written two ways. WITHOUT CALCULATE,
-- SUM inside the iterator never sees the row context: every one
-- of the 251 customers who ordered in Jan–Jun 2026 contributes
-- the WHOLE half's total, and the sum is 251 × PKR 7,715,820 =
-- PKR 1,936,670,820 — a number 251 times too big, with no error
-- and no warning. WITH CALCULATE, context transition turns each
-- row context into a filter context, each customer contributes
-- only their own revenue, and the sum is the correct
-- PKR 7,715,820. The ratio between the two is exactly the
-- active-customer count — which is how you spot this bug in the
-- wild: if an iterated total is N times too big, N is the row
-- count, and a CALCULATE is missing.
--
-- DAX (dax/filter_context_calculate.dax, M10):
--   BROKEN:  SUMX ( VALUES ( customers[customer_code] ),
--                   SUM ( order_items[Net Revenue] ) )
--   CORRECT: SUMX ( VALUES ( customers[customer_code] ),
--                   CALCULATE ( [Total Revenue] ) )
--
-- PERIOD: Jan–Jun 2026.
--
-- RETURNS: 2 rows — the broken version and the correct version.
-- EXPECTED: broken PKR 1,936,670,820 (251 × 7,715,820);
-- correct PKR 7,715,820; ratio 251.00×.
-- COMMON MISTAKE: this IS the common mistake — the most
-- expensive silent error in DAX. A SUM (or any aggregation)
-- inside SUMX / ADDCOLUMNS / FILTER over a table that is not
-- the table being summed reads the whole filter context, not
-- the current row. There is no error message; the only defence
-- is the check: does the iterated total equal [Total Revenue]?

WITH mart AS (
    SELECT
        o.customer_code AS customer_code,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
agg AS (
    SELECT
        COUNT(DISTINCT customer_code) AS active_customers,
        SUM(net_pkr) AS total_pkr
    FROM mart
)
SELECT
    'WITHOUT CALCULATE (broken)' AS version,
    active_customers * total_pkr AS revenue_pkr,
    active_customers AS customers_counted
FROM agg
UNION ALL
SELECT
    'WITH CALCULATE (correct)' AS version,
    total_pkr AS revenue_pkr,
    active_customers AS customers_counted
FROM agg;
