-- Ground truth: doanh thu theo từng bang, nhân viên và danh mục ở fact_sales
-- phải bằng doanh thu tính lại trực tiếp từ Staging, và tổng của mỗi chiều
-- phải bằng tổng doanh thu gốc.
-- Test đạt khi truy vấn không trả về dòng nào.

WITH source_lines AS (
    SELECT
        d.quantity::numeric * d.unit_price::numeric * (1 - d.discount::numeric) AS revenue,
        COALESCE(NULLIF(TRIM(c.state_province), ''), 'Unknown') AS state,
        o.employee_id::text AS employee,
        COALESCE(NULLIF(TRIM(p.category), ''), 'Unknown') AS category
    FROM {{ source('northwind', 'order_details') }} d
    LEFT JOIN {{ source('northwind', 'orders') }} o ON d.order_id = o.id
    LEFT JOIN {{ source('northwind', 'customers') }} c ON o.customer_id = c.id
    LEFT JOIN {{ source('northwind', 'products') }} p ON d.product_id = p.id
),

mart_lines AS (
    SELECT
        f.net_sales AS revenue,
        c.state_province AS state,
        e.employee_id::text AS employee,
        p.category
    FROM {{ ref('fact_sales') }} f
    LEFT JOIN {{ ref('dim_customer') }} c ON f.customer_key = c.customer_key
    LEFT JOIN {{ ref('dim_employee') }} e ON f.employee_key = e.employee_key
    LEFT JOIN {{ ref('dim_product') }} p ON f.product_key = p.product_key
),

expected AS (
    {% for dim in ['state', 'employee', 'category'] -%}
    SELECT '{{ dim }}' AS dimension, {{ dim }} AS member, SUM(revenue) AS revenue
    FROM source_lines GROUP BY {{ dim }}
    UNION ALL
    SELECT '{{ dim }}', '(total)', SUM(revenue) FROM source_lines
    {% if not loop.last %}UNION ALL{% endif %}
    {% endfor %}
),

actual AS (
    {% for dim in ['state', 'employee', 'category'] -%}
    SELECT '{{ dim }}' AS dimension, {{ dim }} AS member, SUM(revenue) AS revenue
    FROM mart_lines GROUP BY {{ dim }}
    UNION ALL
    SELECT '{{ dim }}', '(total)', SUM(revenue) FROM mart_lines
    {% if not loop.last %}UNION ALL{% endif %}
    {% endfor %}
)

SELECT
    COALESCE(e.dimension, a.dimension) AS dimension,
    COALESCE(e.member, a.member) AS member,
    e.revenue AS expected_revenue,
    a.revenue AS actual_revenue
FROM expected e
FULL JOIN actual a
    ON e.dimension = a.dimension
   AND e.member = a.member
WHERE e.revenue IS DISTINCT FROM a.revenue
