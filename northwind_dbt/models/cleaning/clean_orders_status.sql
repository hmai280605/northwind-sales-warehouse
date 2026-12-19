SELECT
    id AS status_id,
    NULLIF(TRIM(status_name), '') AS status_name
FROM {{ source('northwind', 'orders_status') }}
