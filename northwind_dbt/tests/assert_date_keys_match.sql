-- Đơn đã có ngày giao hoặc ngày thanh toán thì key ngày không được là -1.
-- Lỗi ở đây nghĩa là dim_date không phủ đủ khoảng ngày.

SELECT sales_key, shipped_date, shipped_date_key, paid_date, paid_date_key
FROM {{ ref('fact_sales') }}
WHERE (shipped_date IS NOT NULL AND shipped_date_key = -1)
   OR (paid_date IS NOT NULL AND paid_date_key = -1)
