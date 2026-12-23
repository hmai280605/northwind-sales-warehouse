{{ config(materialized='table') }}

SELECT
    -- Surrogate key do warehouse tự sinh; ID gốc giữ ở cột employee_id.
    ROW_NUMBER() OVER (ORDER BY employee_id) AS employee_key,
    employee_id,
    first_name,
    last_name,
    TRIM(CONCAT_WS(' ', first_name, last_name)) AS employee_name,
    COALESCE(job_title, 'Unknown') AS job_title,
    COALESCE(city, 'Unknown') AS city,
    COALESCE(country_region, 'Unknown') AS country_region
FROM {{ ref('clean_employees') }}

UNION ALL

SELECT
    -1, -1, NULL, NULL,
    'Unknown', 'Unknown', 'Unknown', 'Unknown'
