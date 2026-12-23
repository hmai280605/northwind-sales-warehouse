{{ config(materialized='table') }}

-- SCD Type 2: mỗi phiên bản của khách hàng là một dòng, lấy từ snapshot.
-- Key là mã băm của dbt nên không đổi giữa các lần chạy.

SELECT
    dbt_scd_id AS customer_history_key,
    customer_id,
    company,
    first_name,
    last_name,
    city,
    state_province,
    country_region,
    dbt_valid_from AS valid_from,
    dbt_valid_to AS valid_to,
    dbt_valid_to IS NULL AS is_current
FROM {{ ref('snap_customers') }}
