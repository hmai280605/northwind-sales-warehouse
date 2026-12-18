\set ON_ERROR_STOP on
BEGIN;
-- These are two schemas of the same warehouse database, not two databases.
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;
COMMIT;
