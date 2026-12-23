{{ config(materialized='table') }}

SELECT
    -- Surrogate key do warehouse tự sinh; ID gốc giữ ở cột product_id.
    ROW_NUMBER() OVER (ORDER BY product_id) AS product_key,
    product_id,
    product_code,
    COALESCE(product_name, 'Unknown') AS product_name,
    COALESCE(category, 'Unknown') AS category,
    standard_cost,
    list_price,
    discontinued
FROM {{ ref('clean_products') }}

UNION ALL

SELECT
    -1, -1, 'Unknown', 'Unknown',
    'Unknown', NULL::numeric, NULL::numeric, NULL::boolean
