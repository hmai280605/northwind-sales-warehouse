\set ON_ERROR_STOP on
-- Mật khẩu lấy từ biến môi trường của container (file .env).
\getenv metabase_reader_password METABASE_READER_PASSWORD
BEGIN;
-- Các schema trong cùng một database warehouse. Chạy lại nhiều lần vẫn an toàn.
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Tài khoản chỉ đọc cho Metabase: chỉ thấy schema marts.
SELECT format('CREATE ROLE metabase_reader LOGIN PASSWORD %L', :'metabase_reader_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'metabase_reader') \gexec

GRANT CONNECT ON DATABASE warehouse TO metabase_reader;
GRANT USAGE ON SCHEMA marts TO metabase_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA marts TO metabase_reader;
-- dbt tạo lại bảng mỗi lần chạy, nên cần cấp quyền sẵn cho cả bảng tạo sau này.
ALTER DEFAULT PRIVILEGES FOR ROLE warehouse IN SCHEMA marts
    GRANT SELECT ON TABLES TO metabase_reader;
COMMIT;
