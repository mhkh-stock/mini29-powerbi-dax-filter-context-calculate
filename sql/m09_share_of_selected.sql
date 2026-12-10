-- m09 — Share of Selected Categories % (ALLSELECTED)
-- (Power BI DAX Filter Context & CALCULATE Pack, Mini #29 —
-- SAMPLE data only)
--
-- PROBLEM: "share of what you are looking at" — each category's
-- share of the categories the reader has SELECTED, not of the
-- whole shop. ALLSELECTED keeps the slicer's selection and
-- removes only the visual's own row filter. This query fixes
-- the demo selection the guide uses — Electronics + Furniture
-- selected — so the denominator is PKR 5,649,930 (73.23% of
-- the half): Electronics 63.01%, Furniture 36.99%, and the two
-- selected categories sum to 100% between themselves. Kitchen
-- and Stationery are outside the selection, so their
-- share-of-selected is blank — not zero. With no slicer
-- selection, ALLSELECTED is the grand total and M09 equals M04.
--
-- DAX (dax/filter_context_calculate.dax, M09):
--   Share of Selected Categories % =
--   DIVIDE ( [Total Revenue],
--            CALCULATE ( [Total Revenue],
--                        ALLSELECTED ( products[category] ) ) )
-- The selection (Electronics + Furniture) is the guide's demo
-- selection; in Power BI it comes from the reader's slicer, and
-- the SQL below hard-codes that same selection so the numbers
-- can be checked.
--
-- PERIOD: Jan–Jun 2026, one row per category.
--
-- RETURNS: 4 rows, one per category.
-- EXPECTED: selected total PKR 5,649,930 (73.23% of the half);
-- Electronics 63.01% of selected (46.14% of grand);
-- Furniture 36.99% of selected (27.09% of grand); Kitchen and
-- Stationery share-of-selected NULL (blank).
-- COMMON MISTAKE: ALL instead of ALLSELECTED — the denominator
-- becomes the grand total whatever the reader selects, so the
-- "share of selected" never moves and the slicer looks broken.
-- The reverse mistake is ALLSELECTED where ALL belongs: a "% of
-- total" card that changes when the reader touches the slicer
-- is answering a different question than the one on its label.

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
),
totals AS (
    SELECT
        SUM(revenue_pkr) AS grand_pkr,
        SUM(CASE WHEN category IN ('Electronics', 'Furniture')
                 THEN revenue_pkr ELSE 0 END) AS selected_pkr
    FROM by_cat
)
SELECT
    b.category AS category,
    b.revenue_pkr AS revenue_pkr,
    ROUND(b.revenue_pkr * 100.0 / t.grand_pkr, 2)
        AS share_of_grand_total_pct,
    CASE WHEN b.category IN ('Electronics', 'Furniture')
         THEN ROUND(b.revenue_pkr * 100.0 / t.selected_pkr, 2)
         ELSE NULL END AS share_of_selected_pct
FROM by_cat AS b
CROSS JOIN totals AS t
ORDER BY b.revenue_pkr DESC;
