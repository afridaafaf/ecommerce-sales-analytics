-- Headline KPIs for the dashboard's stat tiles.
-- One row, one column per metric.
SELECT
    (SELECT COUNT(DISTINCT invoice)     FROM sales)                     AS orders,
    (SELECT COUNT(DISTINCT customer_id) FROM transactions
      WHERE customer_id IS NOT NULL)                                    AS customers,
    (SELECT COUNT(DISTINCT stock_code)  FROM transactions)              AS products,
    (SELECT COUNT(DISTINCT country)     FROM transactions)              AS countries,
    (SELECT ROUND(SUM(revenue), 2)      FROM sales)                     AS gross_revenue,
    (SELECT ROUND(SUM(revenue), 2)      FROM returns)                   AS returned_value,
    (SELECT ROUND(SUM(revenue), 2)      FROM transactions)              AS net_revenue,
    (SELECT ROUND(SUM(revenue) * 1.0 / COUNT(DISTINCT invoice), 2)
       FROM sales)                                                      AS avg_order_value,
    (SELECT MIN(invoice_date) FROM transactions)                        AS first_date,
    (SELECT MAX(invoice_date) FROM transactions)                        AS last_date;
