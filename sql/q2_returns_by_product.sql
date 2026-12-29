-- Business question 2: which products leak the most value.
--
-- Restricted to products with a meaningful amount of trade (>= 1,000 GBP gross
-- and >= 20 orders) so that a single returned order on an otherwise unsold item
-- cannot produce a misleading 100% return rate.
SELECT
    stock_code,
    MAX(description)                                                    AS description,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END)            AS orders,
    ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2)      AS gross_revenue,
    ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
    ROUND(SUM(revenue), 2)                                              AS net_revenue,
    ROUND(
        100.0 * ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END))
        / NULLIF(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 0)
    , 2)                                                                AS return_rate_pct
FROM transactions
GROUP BY stock_code
HAVING gross_revenue >= 1000
   AND orders >= 20
ORDER BY returned_value DESC;
