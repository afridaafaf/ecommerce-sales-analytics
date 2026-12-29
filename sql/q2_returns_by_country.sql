-- Business question 2: which markets leak the most value.
-- Markets with at least 1,000 GBP of gross trade, so tiny markets with one
-- returned order do not dominate the ranking.
SELECT
    country,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END)            AS orders,
    COUNT(DISTINCT customer_id)                                         AS customers,
    ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2)      AS gross_revenue,
    ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
    ROUND(SUM(revenue), 2)                                              AS net_revenue,
    ROUND(
        100.0 * ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END))
        / NULLIF(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 0)
    , 2)                                                                AS return_rate_pct
FROM transactions
GROUP BY country
HAVING gross_revenue >= 1000
ORDER BY gross_revenue DESC;
