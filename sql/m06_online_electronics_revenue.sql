-- m06 — Online Electronics Revenue: CALCULATE, multiple filters
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: "where exactly is the money?" needs two conditions
-- at once — channel Online AND category Electronics. CALCULATE
-- takes several filter arguments and ANDs them: each one
-- narrows the filter context a step further. The cell is
-- PKR 1,571,350: 20.37% of the half, and 44.14% of all
-- Electronics revenue — the shop's single biggest
-- channel × category cell.
--
-- DAX (dax/filter_context_calculate.dax, M06):
--   Online Electronics Revenue =
--   CALCULATE ( [Total Revenue],
--               orders[channel] = "Online",
--               products[category] = "Electronics" )
-- One CALCULATE, one filter argument per condition. Two nested
-- CALCULATE calls work but hide the intent.
--
-- PERIOD: Jan–Jun 2026, one row per channel × category cell.
--
-- RETURNS: 12 rows (3 channels × 4 categories).
-- EXPECTED: Online × Electronics = PKR 1,571,350. All 12 cells
-- sum to PKR 7,715,820; each channel row and each category
-- column sums to its own total.
-- COMMON MISTAKE: the two conditions in one FILTER with OR
-- when the question asked for AND — that returns
-- Online-everything plus Electronics-everywhere (OR means
-- Online OR Electronics = 3,451,470 + 3,559,950 − 1,571,350 =
-- PKR 5,440,070), not the cell.

WITH mart AS (
    SELECT
        o.channel AS channel,
        p.category AS category,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_code = i.product_code
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
)
SELECT
    channel,
    category,
    SUM(net_pkr) AS revenue_pkr
FROM mart
GROUP BY channel, category
ORDER BY channel, revenue_pkr DESC;
