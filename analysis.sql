-- ============================================================
-- analysis.sql
-- Customer Retention & Funnel Analysis
-- Run against: orders.db (SQLite)
-- ============================================================


-- ── 1. FUNNEL: How many customers reach each order number ────────────────────
-- Shows drop-off at each stage of the purchase lifecycle

SELECT
    order_number,
    COUNT(DISTINCT customer_id)                                      AS customers_at_stage,
    ROUND(
        COUNT(DISTINCT customer_id) * 100.0
        / (SELECT COUNT(DISTINCT customer_id) FROM orders),
        1
    )                                                                AS pct_of_total,
    ROUND(
        100.0 - COUNT(DISTINCT customer_id) * 100.0
        / (SELECT COUNT(DISTINCT customer_id) FROM orders),
        1
    )                                                                AS cumulative_churn_pct
FROM orders
GROUP BY order_number
ORDER BY order_number;


-- ── 2. CHURN CONCENTRATION: customers who never returned after Nth order ─────

SELECT
    max_order                               AS churned_after_order,
    COUNT(*)                                AS customers,
    ROUND(COUNT(*) * 100.0 /
        (SELECT COUNT(DISTINCT customer_id) FROM orders), 1)        AS pct_of_total
FROM (
    SELECT customer_id, MAX(order_number) AS max_order
    FROM orders
    GROUP BY customer_id
) sub
GROUP BY max_order
ORDER BY max_order;


-- ── 3. COHORT RETENTION: Monthly first-order cohorts ────────────────────────
-- For each cohort (month of first order), how many customers
-- came back in months 1, 2, 3 after acquisition?

WITH first_orders AS (
    SELECT
        customer_id,
        MIN(order_date)                                              AS first_order_date,
        STRFTIME('%Y-%m', MIN(order_date))                          AS cohort_month
    FROM orders
    GROUP BY customer_id
),
orders_with_cohort AS (
    SELECT
        o.customer_id,
        o.order_date,
        f.cohort_month,
        CAST(
            (JULIANDAY(o.order_date) - JULIANDAY(f.first_order_date)) / 30
        AS INTEGER)                                                  AS months_since_first
    FROM orders o
    JOIN first_orders f ON o.customer_id = f.customer_id
)
SELECT
    cohort_month,
    months_since_first,
    COUNT(DISTINCT customer_id)                                      AS active_customers
FROM orders_with_cohort
WHERE months_since_first BETWEEN 0 AND 6
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;


-- ── 4. CATEGORY SEGMENTATION: Churn by product category ─────────────────────

SELECT
    category,
    COUNT(DISTINCT customer_id)                                      AS total_customers,
    SUM(CASE WHEN max_order = 1 THEN 1 ELSE 0 END)                 AS one_order_churners,
    ROUND(
        SUM(CASE WHEN max_order = 1 THEN 1 ELSE 0 END) * 100.0
        / COUNT(DISTINCT customer_id), 1
    )                                                                AS churn_rate_pct,
    ROUND(AVG(avg_value), 2)                                         AS avg_order_value
FROM (
    SELECT
        o.customer_id,
        o.category,
        MAX(o.order_number)                                          AS max_order,
        AVG(o.order_value)                                           AS avg_value
    FROM orders o
    GROUP BY o.customer_id, o.category
) sub
GROUP BY category
ORDER BY churn_rate_pct DESC;


-- ── 5. VALUE SEGMENTATION: Churn by order value bucket ──────────────────────

SELECT
    CASE
        WHEN first_value < 300  THEN 'Low (<300)'
        WHEN first_value < 1000 THEN 'Mid (300-1000)'
        ELSE                         'High (1000+)'
    END                                                              AS value_segment,
    COUNT(*)                                                         AS customers,
    ROUND(
        SUM(CASE WHEN max_order = 1 THEN 1 ELSE 0 END) * 100.0
        / COUNT(*), 1
    )                                                                AS churn_rate_pct,
    ROUND(AVG(max_order), 2)                                         AS avg_orders_placed
FROM (
    SELECT
        customer_id,
        MAX(order_number)                                            AS max_order,
        MIN(order_value)                                             AS first_value
    FROM orders
    GROUP BY customer_id
) sub
GROUP BY value_segment
ORDER BY churn_rate_pct DESC;


-- ── 6. REVENUE IMPACT: Lost revenue from early churners ─────────────────────

WITH customer_summary AS (
    SELECT
        customer_id,
        MAX(order_number)   AS total_orders,
        SUM(order_value)    AS total_revenue
    FROM orders
    GROUP BY customer_id
)
SELECT
    'Churned after order 1'                                          AS segment,
    COUNT(*)                                                         AS customers,
    ROUND(SUM(total_revenue), 0)                                     AS actual_revenue,
    ROUND(SUM(total_revenue) * 3, 0)                                 AS potential_revenue_3x,
    ROUND((SUM(total_revenue) * 3 - SUM(total_revenue)), 0)         AS revenue_opportunity
FROM customer_summary
WHERE total_orders = 1

UNION ALL

SELECT
    'Retained (3+ orders)',
    COUNT(*),
    ROUND(SUM(total_revenue), 0),
    NULL,
    NULL
FROM customer_summary
WHERE total_orders >= 3;
