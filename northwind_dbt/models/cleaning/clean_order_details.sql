SELECT
    id AS order_detail_id,
    order_id,
    product_id,
    quantity::numeric AS quantity,
    unit_price::numeric AS unit_price,
    discount::numeric AS discount,
    status_id
FROM {{ source('northwind', 'order_details') }}
