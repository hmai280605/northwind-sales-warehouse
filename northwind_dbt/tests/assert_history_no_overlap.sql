-- Các phiên bản của cùng một sản phẩm hoặc khách hàng không được chồng thời gian lên nhau.
-- Test đạt khi truy vấn không trả về dòng nào.
{% for k in ['product', 'customer'] %}
SELECT '{{ k }}' AS dimension, a.{{ k }}_id AS id, a.valid_from, a.valid_to
FROM {{ ref('dim_' ~ k ~ '_history') }} a
JOIN {{ ref('dim_' ~ k ~ '_history') }} b
    ON a.{{ k }}_id = b.{{ k }}_id
   AND a.{{ k }}_history_key <> b.{{ k }}_history_key
   AND a.valid_from <= b.valid_from
   AND COALESCE(a.valid_to, 'infinity'::timestamp) > b.valid_from
{% if not loop.last %}UNION ALL{% endif %}
{% endfor %}
