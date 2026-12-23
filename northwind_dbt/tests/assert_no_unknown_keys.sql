-- Cảnh báo (không dừng pipeline) khi có dòng fact bị gán vào Unknown (-1).
-- Test relationships không bắt được trường hợp này vì dòng -1 có sẵn trong dimension.
{{ config(severity='warn') }}

SELECT 'fact_sales' AS fact_table, sales_key AS row_key
FROM {{ ref('fact_sales') }}
WHERE -1 IN (customer_key, employee_key, product_key, shipper_key, order_date_key)

UNION ALL

SELECT 'fact_orders', order_key
FROM {{ ref('fact_orders') }}
WHERE -1 IN (customer_key, employee_key, shipper_key, order_date_key)
