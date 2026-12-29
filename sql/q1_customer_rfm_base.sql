-- RFM inputs, one row per identifiable customer.
--
--   recency_days  days between the customer's last purchase and the snapshot
--                 date (the day after the final transaction in the dataset)
--   frequency     number of distinct purchase invoices (returns excluded)
--   monetary      NET revenue: sales less anything that customer sent back,
--                 which is the figure the business actually banks
--
-- Customers whose net revenue is zero or negative (they returned at least as
-- much as they bought) are excluded - they cannot be ranked on value, and are
-- reported separately in the returns analysis.
WITH snapshot AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date
    FROM transactions
)
SELECT
    t.customer_id,
    CAST(JULIANDAY((SELECT snapshot_date FROM snapshot))
         - JULIANDAY(MAX(CASE WHEN t.is_return = 0 THEN t.invoice_date END)) AS INTEGER)
                                                                        AS recency_days,
    COUNT(DISTINCT CASE WHEN t.is_return = 0 THEN t.invoice END)        AS frequency,
    ROUND(SUM(t.revenue), 2)                                            AS monetary,
    ROUND(SUM(CASE WHEN t.is_return = 0 THEN t.revenue ELSE 0 END), 2)  AS gross_spend,
    ROUND(ABS(SUM(CASE WHEN t.is_return = 1 THEN t.revenue ELSE 0 END)), 2)
                                                                        AS returned_value,
    MIN(t.invoice_date)                                                 AS first_purchase,
    MAX(CASE WHEN t.is_return = 0 THEN t.invoice_date END)              AS last_purchase,
    MAX(t.country)                                                      AS country
FROM transactions t
WHERE t.customer_id IS NOT NULL
GROUP BY t.customer_id
HAVING SUM(t.revenue) > 0
   AND COUNT(DISTINCT CASE WHEN t.is_return = 0 THEN t.invoice END) > 0
ORDER BY monetary DESC;
