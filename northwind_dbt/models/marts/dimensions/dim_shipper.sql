{{ config(materialized='table') }}

SELECT
    shipper_id AS shipper_key,
    shipper_id,
    COALESCE(company, 'Unknown') AS company,
    COALESCE(city, 'Unknown') AS city,
    COALESCE(country_region, 'Unknown') AS country_region
FROM {{ ref('clean_shippers') }}

UNION ALL

SELECT
    -1, -1, 'Unknown', 'Unknown', 'Unknown'
