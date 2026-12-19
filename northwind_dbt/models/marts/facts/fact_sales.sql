{{ config(materialized='table') }}

SELECT
    od.order_detail_id AS sales_key,
    od.order_detail_id,
    od.order_id,

    COALESCE(dc.customer_key, -1) AS customer_key,
    COALESCE(de.employee_key, -1) AS employee_key,
    COALESCE(dp.product_key, -1) AS product_key,
    COALESCE(ds.shipper_key, -1) AS shipper_key,

    COALESCE(dd.date_key, -1) AS order_date_key,
    COALESCE(sd.date_key, -1) AS shipped_date_key,
    COALESCE(pd.date_key, -1) AS paid_date_key,

    o.order_date,
    o.shipped_date,
    o.paid_date,

    o.ship_city,
    o.ship_state_province,
    o.ship_country_region,
    o.payment_type,

    os.status_name AS order_status,
    ods.status_name AS order_detail_status,

    od.quantity,
    od.unit_price,
    od.discount AS discount_rate,

    od.quantity * od.unit_price AS gross_sales,

    od.quantity * od.unit_price * od.discount AS discount_amount,

    od.quantity * od.unit_price * (1 - od.discount) AS net_sales,

    dp.standard_cost AS unit_cost,

    od.quantity * dp.standard_cost AS total_cost,

    od.quantity * od.unit_price * (1 - od.discount)
        - od.quantity * dp.standard_cost AS gross_profit

FROM {{ ref('clean_order_details') }} od

LEFT JOIN {{ ref('clean_orders') }} o
    ON od.order_id = o.order_id

LEFT JOIN {{ ref('dim_customer') }} dc
    ON o.customer_id = dc.customer_id

LEFT JOIN {{ ref('dim_employee') }} de
    ON o.employee_id = de.employee_id

LEFT JOIN {{ ref('dim_product') }} dp
    ON od.product_id = dp.product_id

LEFT JOIN {{ ref('dim_shipper') }} ds
    ON o.shipper_id = ds.shipper_id

LEFT JOIN {{ ref('dim_date') }} dd
    ON o.order_date = dd.full_date

LEFT JOIN {{ ref('dim_date') }} sd
    ON o.shipped_date = sd.full_date

LEFT JOIN {{ ref('dim_date') }} pd
    ON o.paid_date = pd.full_date

LEFT JOIN {{ ref('clean_orders_status') }} os
    ON o.status_id = os.status_id

LEFT JOIN {{ ref('clean_order_details_status') }} ods
    ON od.status_id = ods.status_id

