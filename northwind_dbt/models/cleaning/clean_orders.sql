SELECT
    id AS order_id,
    customer_id,
    employee_id,
    shipper_id,
    order_date::date AS order_date,
    shipped_date::date AS shipped_date,
    paid_date::date AS paid_date,
    NULLIF(TRIM(ship_city), '') AS ship_city,
    NULLIF(TRIM(ship_state_province), '') AS ship_state_province,
    NULLIF(TRIM(ship_country_region), '') AS ship_country_region,
    shipping_fee::numeric AS shipping_fee,
    taxes::numeric AS taxes,
    NULLIF(TRIM(payment_type), '') AS payment_type,
    status_id
FROM {{ source('northwind', 'orders') }}
