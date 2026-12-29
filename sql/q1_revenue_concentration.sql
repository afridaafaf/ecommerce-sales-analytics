-- Revenue concentration: how much of the book sits with the top customers.
--
-- Uses window functions to build a Pareto curve in one pass - customers are
-- ranked by net revenue, then a running total is divided by the grand total to
-- give the cumulative share at every rank.
WITH customer_revenue AS (
    SELECT customer_id,
           SUM(revenue) AS net_revenue
    FROM transactions
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
    HAVING SUM(revenue) > 0
),
ranked AS (
    SELECT
        customer_id,
        net_revenue,
        ROW_NUMBER() OVER (ORDER BY net_revenue DESC)  AS revenue_rank,
        SUM(net_revenue) OVER (
            ORDER BY net_revenue DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        )                                              AS cumulative_revenue,
        SUM(net_revenue) OVER ()                       AS total_revenue,
        COUNT(*)         OVER ()                       AS total_customers
    FROM customer_revenue
)
SELECT
    revenue_rank,
    customer_id,
    ROUND(net_revenue, 2)                                          AS net_revenue,
    ROUND(cumulative_revenue, 2)                                   AS cumulative_revenue,
    ROUND(100.0 * revenue_rank / total_customers, 4)               AS customer_pct,
    ROUND(100.0 * cumulative_revenue / total_revenue, 4)           AS cumulative_revenue_pct
FROM ranked
ORDER BY revenue_rank;
