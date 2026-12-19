SELECT
    id AS employee_id,
    NULLIF(TRIM(first_name), '') AS first_name,
    NULLIF(TRIM(last_name), '') AS last_name,
    NULLIF(TRIM(job_title), '') AS job_title,
    NULLIF(TRIM(city), '') AS city,
    NULLIF(TRIM(country_region), '') AS country_region
FROM {{ source('northwind', 'employees') }}
