-- m04 — Revenue Share %: the filter-context demo
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: "what share of the shop is each category?" The
-- numerator is the category's revenue in the current filter
-- context; the denominator is the same measure with the
-- category filter removed (M02). Electronics 46.14%, Furniture
-- 27.09%, Kitchen 23.65%, Stationery 3.12% — and the shares
-- sum to exactly 100.00%.
--
-- DAX (dax/filter_context_calculate.dax, M04):
--   Revenue Share % =
--   DIVIDE ( [Total Revenue],
--            CALCULATE ( [Total Revenue],
--                        ALL ( products[category] ) ) )
-- The denominator must be evaluated in a DIFFERENT filter
-- context, and only CALCULATE can change the context.
--
-- PERIOD: Jan–Jun 2026, one row per category.
--
-- RETURNS: 4 rows, one per category.
-- EXPECTED: Electronics 46.14% · Furniture 27.09% ·
-- Kitchen 23.65% · Stationery 3.12%; shares sum to 100.00%.
-- COMMON MISTAKE: DIVIDE ( [Total Revenue], [Total Revenue] )
-- — numerator and denominator in the SAME filter context, so
-- every row divides a number by itself and returns 100%. The
-- single most common DAX bug in the wild: a share measure that
-- reads 100% everywhere.

WITH mart AS (
    SELECT
        p.category AS category,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_code = i.product_code
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
by_cat AS (
    SELECT category, SUM(net_pkr) AS revenue_pkr
    FROM mart
    GROUP BY category
)
SELECT
    category,
    revenue_pkr,
    ROUND(revenue_pkr * 100.0 / SUM(revenue_pkr) OVER (), 2)
        AS revenue_share_pct
FROM by_cat
ORDER BY revenue_pkr DESC;
