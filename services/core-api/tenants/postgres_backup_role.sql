-- TalentTrace PostgreSQL 16 Dedicated Least-Privilege Backup Role
-- Purpose:
--   Allows full logical backups (`pg_dump -Fc`) across all 38 FORCE RLS tenant tables
--   WITHOUT granting BYPASSRLS to `talenttrace_app` or exposing `rls_internal.context_keys`.
-- Usage:
--   psql -U postgres -h 127.0.0.1 -p 5432 -d talenttrace -v backup_password="<SECRET>" -f services/core-api/tenants/postgres_backup_role.sql

\set ON_ERROR_STOP on

\if :{?backup_password}
\else
\echo 'ERROR: Missing required psql variable: -v backup_password=...'
\quit 2
\endif

SELECT current_database() AS active_db \gset

BEGIN;

SELECT set_config('tt_backup.pw', :'backup_password', true);

DO $$
DECLARE
    v_db text := current_database();
    v_pw text := NULLIF(current_setting('tt_backup.pw', true), '');
BEGIN
    IF v_db IN ('postgres', 'template0', 'template1') THEN
        RAISE EXCEPTION 'Refusing to provision backup role on system database "%".', v_db;
    END IF;
    IF v_pw IS NULL OR length(btrim(v_pw)) < 16 OR v_pw <> btrim(v_pw) THEN
        RAISE EXCEPTION 'Backup password must be at least 16 non-whitespace characters.';
    END IF;
    IF v_pw ~ '^<.*>$' OR v_pw ~* '(changeme|replace-with|placeholder|password|secret|test1234)' THEN
        RAISE EXCEPTION 'Placeholder or weak backup password rejected.';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace_backup') THEN
        EXECUTE format(
            'CREATE ROLE talenttrace_backup WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT BYPASSRLS CONNECTION LIMIT 4',
            v_pw
        );
    ELSE
        EXECUTE format(
            'ALTER ROLE talenttrace_backup WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT BYPASSRLS CONNECTION LIMIT 4',
            v_pw
        );
    END IF;
    PERFORM set_config('tt_backup.pw', '', true);
END
$$;

-- Least-privilege read-only access for public schema only (NEVER expose rls_internal HMAC secrets)
GRANT CONNECT ON DATABASE :"active_db" TO talenttrace_backup;
REVOKE ALL ON SCHEMA rls_internal FROM talenttrace_backup;
REVOKE ALL ON ALL TABLES IN SCHEMA rls_internal FROM talenttrace_backup;

GRANT USAGE ON SCHEMA public TO talenttrace_backup;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO talenttrace_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO talenttrace_backup;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO talenttrace_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON SEQUENCES TO talenttrace_backup;

COMMIT;
