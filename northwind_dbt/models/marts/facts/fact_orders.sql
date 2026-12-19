{{ config(materialized='table') }}

-- Grain: mỗi dòng là một đơn hàng.
-- Phí ship và thuế chỉ có ở mức đơn hàng nên đặt tại đây, không đưa vào fact_sales
-- (nếu đưa vào, đơn có nhiều dòng sản phẩm sẽ bị cộng lặp).

WITH order_lines AS (
    SELECT
        order_id,
        COUNT(*) AS line_count,
        SUM(quantity) AS total_quantity,
        SUM(gross_sales) AS gross_sales,
        SUM(discount_amount) AS discount_amount,
        SUM(net_sales) AS net_sales
    FROM {{ ref('fact_sales') }}
    GROUP BY order_id
)

SELECT
    o.order_id AS order_key,
    o.order_id,

    COALESCE(dc.customer_key, -1) AS customer_key,
    COALESCE(de.employee_key, -1) AS employee_key,
    COALESCE(ds.shipper_key, -1) AS shipper_key,

    COALESCE(od.date_key, -1) AS order_date_key,
    COALESCE(sd.date_key, -1) AS shipped_date_key,
    COALESCE(pd.date_key, -1) AS paid_date_key,

    COALESCE(os.status_name, 'Unknown') AS order_status,
    COALESCE(o.payment_type, 'Unknown') AS payment_type,

    COALESCE(ol.line_count, 0) AS line_count,
    COALESCE(ol.total_quantity, 0) AS total_quantity,
    COALESCE(ol.gross_sales, 0) AS gross_sales,
    COALESCE(ol.discount_amount, 0) AS discount_amount,
    COALESCE(ol.net_sales, 0) AS net_sales,

    COALESCE(o.shipping_fee, 0) AS shipping_fee,
    COALESCE(o.taxes, 0) AS taxes,
    COALESCE(ol.net_sales, 0)
        + COALESCE(o.shipping_fee, 0)
        + COALESCE(o.taxes, 0) AS order_total,

    -- NULL khi đơn chưa giao hoặc chưa thanh toán
    o.shipped_date - o.order_date AS days_to_ship,
    o.paid_date - o.order_date AS days_to_pay

FROM {{ ref('clean_orders') }} o

LEFT JOIN order_lines ol
    ON o.order_id = ol.order_id

LEFT JOIN {{ ref('dim_customer') }} dc
    ON o.customer_id = dc.customer_id

LEFT JOIN {{ ref('dim_employee') }} de
    ON o.employee_id = de.employee_id

LEFT JOIN {{ ref('dim_shipper') }} ds
    ON o.shipper_id = ds.shipper_id

LEFT JOIN {{ ref('dim_date') }} od
    ON o.order_date = od.full_date

LEFT JOIN {{ ref('dim_date') }} sd
    ON o.shipped_date = sd.full_date

LEFT JOIN {{ ref('dim_date') }} pd
    ON o.paid_date = pd.full_date

LEFT JOIN {{ ref('clean_orders_status') }} os
    ON o.status_id = os.status_id
