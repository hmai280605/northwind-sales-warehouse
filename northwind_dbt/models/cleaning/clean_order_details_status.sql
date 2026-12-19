SELECT
    id AS status_id,
    NULLIF(TRIM(status_name), '') AS status_name
FROM {{ source('northwind', 'order_details_status') }}
