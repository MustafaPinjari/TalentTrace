-- Rollback for TalentTrace Dedicated Backup Role
\set ON_ERROR_STOP on
SELECT current_database() AS active_db \gset

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace_backup') THEN
        ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT ON TABLES FROM talenttrace_backup;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT ON SEQUENCES FROM talenttrace_backup;
        REVOKE ALL ON ALL TABLES IN SCHEMA public FROM talenttrace_backup;
        REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM talenttrace_backup;
        REVOKE USAGE ON SCHEMA public FROM talenttrace_backup;
        EXECUTE format('REVOKE CONNECT ON DATABASE %I FROM talenttrace_backup', current_database());
    END IF;
END
$$;

COMMIT;
