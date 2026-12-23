{{ config(materialized='table') }}

-- Dùng chung cho ngày đặt, ngày giao và ngày thanh toán, nên lịch phủ cả ba cột
-- và lấy trọn năm. Nếu chỉ theo ngày đặt, ngày giao sang năm sau sẽ bị gán -1.
WITH bounds AS (
    SELECT
        LEAST(MIN(order_date), MIN(shipped_date), MIN(paid_date)) AS first_date,
        GREATEST(MAX(order_date), MAX(shipped_date), MAX(paid_date)) AS last_date
    FROM {{ ref('clean_orders') }}
),

date_range AS (
    SELECT generate_series(
        DATE_TRUNC('year', first_date),
        DATE_TRUNC('year', last_date) + INTERVAL '1 year - 1 day',
        INTERVAL '1 day'
    )::date AS full_date
    FROM bounds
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
