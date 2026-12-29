-- Business question 2: isolate rapid order-entry reversals.
--
-- A cancellation is treated as an order-entry reversal (a keying correction)
-- rather than a genuine customer return when a sale line exists for the SAME
-- customer, the SAME stock code and an IDENTICAL quantity within 24 hours.
-- A real return involves picking, shipping and a customer changing their mind;
-- it does not come back the same day with the quantity matching to the unit.
--
-- This matters because a small number of mistyped bulk orders dominate the
-- headline return figure, and treating them as returns overstates the problem
-- by roughly a factor of two.
SELECT
    r.invoice                                   AS return_invoice,
    MIN(s.invoice)                              AS original_invoice,
    r.stock_code,
    MAX(r.description)                          AS description,
    r.customer_id,
    ABS(r.quantity)                             AS quantity,
    ROUND(ABS(r.revenue), 2)                    AS reversed_value,
    MIN(s.invoice_date)                         AS sale_date,
    r.invoice_date                              AS reversal_date,
    ROUND((JULIANDAY(r.invoice_date) - JULIANDAY(MIN(s.invoice_date))) * 24, 2)
                                                AS hours_to_reverse
FROM returns r
JOIN sales  s
  ON  s.customer_id = r.customer_id
 AND  s.stock_code  = r.stock_code
 AND  s.quantity    = ABS(r.quantity)
 AND  JULIANDAY(r.invoice_date) - JULIANDAY(s.invoice_date) BETWEEN 0 AND 1
WHERE r.customer_id IS NOT NULL
GROUP BY r.invoice, r.stock_code, r.quantity, r.revenue, r.invoice_date
ORDER BY reversed_value DESC;
