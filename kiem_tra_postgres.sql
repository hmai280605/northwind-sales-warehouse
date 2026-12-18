\set ON_ERROR_STOP on
SELECT current_database() AS database, current_schema() AS schema;
SELECT count(*) AS source_table_count FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';
SELECT 'orders' AS table_name, count(*) AS row_count FROM public."orders"
UNION ALL
SELECT 'order_details' AS table_name, count(*) AS row_count FROM public."order_details"
UNION ALL
SELECT 'customers' AS table_name, count(*) AS row_count FROM public."customers"
UNION ALL
SELECT 'products' AS table_name, count(*) AS row_count FROM public."products"
UNION ALL
SELECT 'employees' AS table_name, count(*) AS row_count FROM public."employees"
UNION ALL
SELECT 'shippers' AS table_name, count(*) AS row_count FROM public."shippers"
UNION ALL
SELECT 'orders_status' AS table_name, count(*) AS row_count FROM public."orders_status"
UNION ALL
SELECT 'order_details_status' AS table_name, count(*) AS row_count FROM public."order_details_status";
SELECT COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS customers_with_orders, MIN(order_date)::date AS first_order, MAX(order_date)::date AS last_order FROM public.orders;
SELECT COUNT(*) AS order_lines, ROUND(SUM(quantity * unit_price * (1 - discount)), 2) AS net_order_line_amount FROM public.order_details;
SELECT status_id, count(*) AS orders FROM public.orders GROUP BY status_id ORDER BY status_id;
