{{ config(materialized='table') }}

-- SCD Type 2: mỗi phiên bản của sản phẩm là một dòng, lấy từ snapshot.
-- Key là mã băm của dbt nên không đổi giữa các lần chạy.

SELECT
    dbt_scd_id AS product_history_key,
    product_id,
    product_code,
    product_name,
    category,
    standard_cost,
    list_price,
    discontinued,
    dbt_valid_from AS valid_from,
    dbt_valid_to AS valid_to,
    dbt_valid_to IS NULL AS is_current
FROM {{ ref('snap_products') }}
