-- Top products by net revenue - the portfolio context for the returns analysis.
SELECT
    stock_code,
    MAX(description)                                           AS description,
    SUM(CASE WHEN is_return = 0 THEN quantity ELSE 0 END)      AS units_sold,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END)   AS orders,
    ROUND(SUM(revenue), 2)                                     AS net_revenue
FROM transactions
GROUP BY stock_code
ORDER BY net_revenue DESC
LIMIT 15;
