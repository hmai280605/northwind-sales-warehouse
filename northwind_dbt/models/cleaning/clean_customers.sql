SELECT
    id AS customer_id,
    NULLIF(TRIM(company), '') AS company,
    NULLIF(TRIM(first_name), '') AS first_name,
    NULLIF(TRIM(last_name), '') AS last_name,
    NULLIF(TRIM(job_title), '') AS job_title,
    NULLIF(TRIM(city), '') AS city,
    NULLIF(TRIM(state_province), '') AS state_province,
    NULLIF(TRIM(country_region), '') AS country_region
FROM {{ source('northwind', 'customers') }}
