-- Doi soat so dong va doanh thu cua fact_sales voi Staging.
-- Test dat khi truy van khong tra ve dong nao.
WITH s AS (
    SELECT
        COUNT(*) AS line_count,
        SUM(quantity::numeric * unit_price::numeric * (1 - discount::numeric)) AS net_sales
    FROM {{ source('northwind', 'order_details') }}
),
f AS (
    SELECT COUNT(*) AS line_count, SUM(net_sales) AS net_sales
    FROM {{ ref('fact_sales') }}
)
SELECT *
FROM f CROSS JOIN s
WHERE f.line_count IS DISTINCT FROM s.line_count
   OR f.net_sales IS DISTINCT FROM s.net_sales
