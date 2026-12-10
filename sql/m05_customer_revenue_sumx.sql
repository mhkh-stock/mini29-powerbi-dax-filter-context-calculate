-- m05 — Customer Revenue, SUMX + CALCULATE: context transition
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: add up 251 separate customer revenues and prove the
-- total equals the half total. SUMX iterates the customers who
-- ordered in the current filter context (251 in Jan–Jun 2026);
-- CALCULATE inside the iterator turns each row context into a
-- filter context, so each customer contributes only THEIR OWN
-- revenue. The sum is PKR 7,715,820 — exactly [Total Revenue] —
-- which is the proof the transition worked.
--
-- DAX (dax/filter_context_calculate.dax, M05):
--   Customer Revenue (SUMX) =
--   SUMX ( VALUES ( customers[customer_code] ),
--          CALCULATE ( [Total Revenue] ) )
-- Without CALCULATE the same SUMX returns 251 × the total
-- (see sql/m10 — the teaching contrast).
--
-- PERIOD: Jan–Jun 2026, one row per active customer.
--
-- RETURNS: 251 rows, one per customer who ordered in the half,
-- ordered by revenue descending.
-- EXPECTED: sum of all rows = PKR 7,715,820. Top customer
-- CUST-045: PKR 135,480. Median customer: PKR 25,500.
-- Average per active customer: PKR 30,740.32. Top 10 customers:
-- 13.25% of the half.
-- COMMON MISTAKE: a bare SUM inside the iterator (M10) — the
-- row context never becomes a filter context, SUM returns the
-- whole half's total for every customer, and the result is 251
-- times too big, with no error and no warning.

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
by_cust AS (
    SELECT customer_code, SUM(net_pkr) AS revenue_pkr
    FROM mart
    GROUP BY customer_code
)
SELECT
    customer_code,
    revenue_pkr,
    ROUND(revenue_pkr * 100.0 / SUM(revenue_pkr) OVER (), 2)
        AS share_of_total_pct
FROM by_cust
ORDER BY revenue_pkr DESC, customer_code;
