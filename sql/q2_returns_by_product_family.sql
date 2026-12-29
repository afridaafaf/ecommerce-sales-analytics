-- Business question 2: return rates rolled up to the product FAMILY.
--
-- Colour and size variants share a numeric stock-code root with a letter suffix
-- (79323W, 79323P, 79323GR ... are all the same lamp in different colours).
-- Stripping the suffix groups the variants back together, which separates two
-- very different stories:
--
--   one bad variant  -> a colour nobody wanted, a merchandising problem
--   every variant bad -> the product itself is faulty, an engineering problem
--
-- A family whose return rate is high across ALL its variants is the second kind,
-- and is the stronger signal to act on.
WITH family AS (
    SELECT
        SUBSTR(stock_code, 1, 5) AS family_code,
        stock_code,
        description,
        revenue,
        invoice,
        is_return
    FROM transactions
    WHERE stock_code GLOB '[0-9][0-9][0-9][0-9][0-9]*'
)
SELECT
    family_code,
    COUNT(DISTINCT stock_code)                                          AS variants,
    MAX(description)                                                    AS example_description,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END)            AS orders,
    ROUND(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 2)      AS gross_revenue,
    ROUND(ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END)), 2) AS returned_value,
    ROUND(
        100.0 * ABS(SUM(CASE WHEN is_return = 1 THEN revenue ELSE 0 END))
        / NULLIF(SUM(CASE WHEN is_return = 0 THEN revenue ELSE 0 END), 0)
    , 2)                                                                AS return_rate_pct
FROM family
GROUP BY family_code
HAVING variants >= 3
   AND gross_revenue >= 10000
   AND orders >= 50
ORDER BY return_rate_pct DESC;
