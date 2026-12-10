-- m02 — Revenue All Categories: ignoring a slicer (ALL)
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: a category breakdown shows each category's own
-- revenue, but a "% of total" or a grand-total column needs the
-- total next to it — a total that must NOT move when the reader
-- touches the category slicer. CALCULATE with
-- ALL(products[category]) removes the category filter and
-- returns the half total on every row: PKR 7,715,820, four
-- times. This is the denominator M04 divides by.
--
-- DAX (dax/filter_context_calculate.dax, M02):
--   Revenue All Categories =
--   CALCULATE ( [Total Revenue], ALL ( products[category] ) )
-- ALL on the category column only: ALL ( products ) would also
-- drop a product-name filter. And a bare SUM with no CALCULATE
-- never changes the filter context at all — it returns the
-- category's own revenue, not the total.
--
-- PERIOD: Jan–Jun 2026, one row per category.
--
-- RETURNS: 4 rows, one per category.
-- EXPECTED: revenue_all_categories_pkr = 7,715,820 on every row.
-- Category revenues: Electronics 3,559,950 · Furniture 2,089,980 ·
-- Kitchen 1,824,930 · Stationery 240,960.
-- COMMON MISTAKE: writing the measure without CALCULATE —
-- SUM ( order_items[Net Revenue] ) in a category row returns
-- that category's revenue, because a bare aggregation never
-- changes the filter context it is handed.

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
    SUM(revenue_pkr) OVER () AS revenue_all_categories_pkr
FROM by_cat
ORDER BY revenue_pkr DESC;
