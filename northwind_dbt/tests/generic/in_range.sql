{# Báo lỗi các dòng nằm ngoài khoảng [min_value, max_value]. NULL được bỏ qua (dùng not_null để bắt). #}
{% test in_range(model, column_name, min_value=none, max_value=none) %}

SELECT *
FROM {{ model }}
WHERE FALSE
{%- if min_value is not none %}
   OR {{ column_name }} < {{ min_value }}
{%- endif %}
{%- if max_value is not none %}
   OR {{ column_name }} > {{ max_value }}
{%- endif %}

{% endtest %}
