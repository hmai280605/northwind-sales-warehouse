SELECT
    id AS product_id,
    NULLIF(TRIM(product_code), '') AS product_code,
    NULLIF(TRIM(product_name), '') AS product_name,
    NULLIF(TRIM(category), '') AS category,
    standard_cost::numeric AS standard_cost,
    list_price::numeric AS list_price,
    discontinued::boolean AS discontinued
FROM {{ source('northwind', 'products') }}
