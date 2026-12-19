SELECT
    id AS shipper_id,
    NULLIF(TRIM(company), '') AS company,
    NULLIF(TRIM(city), '') AS city,
    NULLIF(TRIM(country_region), '') AS country_region
FROM {{ source('northwind', 'shippers') }}
