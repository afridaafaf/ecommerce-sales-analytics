-- Monthly gross revenue, returned value and net revenue.
-- All three are GBP, so they share a single axis on the trend chart.
SELECT
    invoice_month,
    ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2)      AS gross_revenue,
    ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
    ROUND(SUM(revenue), 2)                                              AS net_revenue,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END)            AS orders,
    COUNT(DISTINCT customer_id)                                         AS active_customers
FROM transactions
GROUP BY invoice_month
ORDER BY invoice_month;
