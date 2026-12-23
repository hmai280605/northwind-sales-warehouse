{{ config(materialized='table') }}

SELECT
    -- Surrogate key do warehouse tự sinh; ID gốc giữ ở cột customer_id.
    ROW_NUMBER() OVER (ORDER BY customer_id) AS customer_key,
    customer_id,
    COALESCE(company, 'Unknown') AS company,
    first_name,
    last_name,
    TRIM(CONCAT_WS(' ', first_name, last_name)) AS customer_name,
    job_title,
    COALESCE(city, 'Unknown') AS city,
    COALESCE(state_province, 'Unknown') AS state_province,
    COALESCE(country_region, 'Unknown') AS country_region
FROM {{ ref('clean_customers') }}

UNION ALL

SELECT
    -1, -1, 'Unknown', NULL, NULL,
    'Unknown', NULL, 'Unknown', 'Unknown', 'Unknown'
