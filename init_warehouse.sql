\set ON_ERROR_STOP on
BEGIN;
-- Các schema trong cùng một database warehouse. Chạy lại nhiều lần vẫn an toàn.
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Tài khoản chỉ đọc cho Metabase: chỉ thấy schema marts.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'metabase_reader') THEN
        CREATE ROLE metabase_reader LOGIN PASSWORD 'metabase_reader';
    END IF;
END $$;

GRANT CONNECT ON DATABASE warehouse TO metabase_reader;
GRANT USAGE ON SCHEMA marts TO metabase_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA marts TO metabase_reader;
-- dbt tạo lại bảng mỗi lần chạy, nên cần cấp quyền sẵn cho cả bảng tạo sau này.
ALTER DEFAULT PRIVILEGES FOR ROLE warehouse IN SCHEMA marts
    GRANT SELECT ON TABLES TO metabase_reader;
COMMIT;
