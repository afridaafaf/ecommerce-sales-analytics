-- Business question 2: how the return rate moves over time.
-- Return rate is measured by VALUE (returned GBP / gross GBP), which is what
-- hits the margin, rather than by line count.
SELECT
    invoice_month,
    ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2)      AS gross_revenue,
    ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
    ROUND(
        100.0 * ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END))
        / NULLIF(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 0)
    , 2)                                                                AS return_rate_pct
FROM transactions
GROUP BY invoice_month
ORDER BY invoice_month;
