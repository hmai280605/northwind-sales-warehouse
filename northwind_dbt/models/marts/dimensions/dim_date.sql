{{ config(materialized='table') }}

WITH date_range AS (
    SELECT generate_series(
        (SELECT MIN(order_date) FROM {{ ref('clean_orders') }}),
        (SELECT MAX(order_date) FROM {{ ref('clean_orders') }}),
        INTERVAL '1 day'
    )::date AS full_date
)

SELECT
    TO_CHAR(full_date, 'YYYYMMDD')::integer AS date_key,
    full_date,
    EXTRACT(DAY FROM full_date)::integer AS day,
    EXTRACT(MONTH FROM full_date)::integer AS month,
    TO_CHAR(full_date, 'FMMonth') AS month_name,
    EXTRACT(QUARTER FROM full_date)::integer AS quarter,
    EXTRACT(YEAR FROM full_date)::integer AS year,
    EXTRACT(ISODOW FROM full_date)::integer AS day_of_week,
    EXTRACT(ISODOW FROM full_date) IN (6, 7) AS is_weekend
FROM date_range

UNION ALL

SELECT
    -1,
    NULL::date,
    NULL::integer,
    NULL::integer,
    'Unknown',
    NULL::integer,
    NULL::integer,
    NULL::integer,
    NULL::boolean
