-- Đối soát fact_orders với Staging và fact_sales.
-- Test đạt khi truy vấn không trả về dòng nào.

WITH source_orders AS (
    SELECT
        COUNT(*) AS order_count,
        SUM(shipping_fee::numeric) AS shipping_fee,
        SUM(taxes::numeric) AS taxes
    FROM {{ source('northwind', 'orders') }}
),

sales AS (
    SELECT SUM(net_sales) AS net_sales
    FROM {{ ref('fact_sales') }}
),

orders AS (
    SELECT
        COUNT(*) AS order_count,
        SUM(shipping_fee) AS shipping_fee,
        SUM(taxes) AS taxes,
        SUM(net_sales) AS net_sales
    FROM {{ ref('fact_orders') }}
)

SELECT *
FROM orders f
CROSS JOIN source_orders s
CROSS JOIN sales x
WHERE f.order_count IS DISTINCT FROM s.order_count
   OR f.shipping_fee IS DISTINCT FROM s.shipping_fee
   OR f.taxes IS DISTINCT FROM s.taxes
   OR f.net_sales IS DISTINCT FROM x.net_sales
