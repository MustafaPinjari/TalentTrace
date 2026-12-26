-- Symmetric & Idempotent Rollback Script for TalentTrace PostgreSQL 3-Role Separation
-- Execute as `postgres` on target database when reverting role separation:
--   psql -U postgres -h 127.0.0.1 -p 5432 -d <target_db> -f services/core-api/tenants/postgres_role_separation_rollback.sql
-- Optionally override `-v bootstrap_role=<role_name>` (default: talenttrace_user).
-- Preserves data intact; cluster roles themselves are retained unless dropped manually after verification.

\set ON_ERROR_STOP on

\if :{?bootstrap_role}
\else
\set bootstrap_role talenttrace_user
\endif

SELECT current_database() AS active_db \gset

BEGIN;

SELECT set_config('tt_cutover.bootstrap_role', :'bootstrap_role', true);

DO $$
DECLARE
    v_db text := current_database();
    v_bootstrap text := current_setting('tt_cutover.bootstrap_role', true);
    v_role text;
BEGIN
    IF v_db IN ('postgres', 'template0', 'template1') THEN
        RAISE EXCEPTION 'Refusing to run rollback against system database "%".', v_db;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_bootstrap) THEN
        RAISE EXCEPTION 'Target bootstrap role "%" does not exist.', v_bootstrap;
    END IF;

    -- Restore bootstrap role flags (excluding superuser/bypassrls)
    EXECUTE format('ALTER ROLE %I WITH LOGIN CREATEDB NOSUPERUSER NOCREATEROLE NOBYPASSRLS', v_bootstrap);

    -- Clean up role memberships & default privileges if `talenttrace_owner` exists
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace_owner') THEN
        -- Revoke default privileges established for `talenttrace_owner`
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace_app') THEN
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
                REVOKE ALL ON TABLES FROM talenttrace_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
                REVOKE ALL ON SEQUENCES FROM talenttrace_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE ALL ON TABLES FROM talenttrace_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE ALL ON SEQUENCES FROM talenttrace_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE EXECUTE ON FUNCTIONS FROM talenttrace_app;
        END IF;

        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace_dba') THEN
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
                REVOKE ALL ON TABLES FROM talenttrace_dba;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
                REVOKE ALL ON SEQUENCES FROM talenttrace_dba;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE ALL ON TABLES FROM talenttrace_dba;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE ALL ON SEQUENCES FROM talenttrace_dba;
            ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
                REVOKE EXECUTE ON FUNCTIONS FROM talenttrace_dba;
        END IF;

        ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
            GRANT EXECUTE ON FUNCTIONS TO PUBLIC;
        ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
            GRANT EXECUTE ON FUNCTIONS TO PUBLIC;

        -- Transfer object ownership back from talenttrace_owner -> bootstrap role
        EXECUTE format('REASSIGN OWNED BY talenttrace_owner TO %I', v_bootstrap);
    END IF;

    -- Revoke all object, schema, and database privileges from runtime & DBA roles
    FOREACH v_role IN ARRAY ARRAY['talenttrace_app', 'talenttrace_dba'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_role) THEN
            EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA public FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA rls_internal FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA rls_internal FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON SCHEMA public, rls_internal FROM %I', v_role);
            EXECUTE format('REVOKE ALL ON DATABASE %I FROM %I', v_db, v_role);

            -- Clean any accidental role memberships between separated roles and bootstrap role
            IF EXISTS (
                SELECT 1
                FROM pg_auth_members m
                JOIN pg_roles r ON r.oid = m.roleid
                JOIN pg_roles u ON u.oid = m.member
                WHERE r.rolname = v_role AND u.rolname = v_bootstrap
            ) THEN
                EXECUTE format('REVOKE %I FROM %I', v_role, v_bootstrap);
            END IF;
        END IF;
    END LOOP;
END
$$;

-- Restore pre-cutover database, schema, and bootstrap role ownership/ACLs
ALTER DATABASE :"active_db" OWNER TO postgres;
ALTER SCHEMA public OWNER TO pg_database_owner;
ALTER SCHEMA rls_internal OWNER TO :"bootstrap_role";

GRANT CONNECT, CREATE, TEMPORARY ON DATABASE :"active_db" TO :"bootstrap_role";
GRANT USAGE ON SCHEMA public TO PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO :"bootstrap_role";
GRANT ALL ON SCHEMA rls_internal TO :"bootstrap_role";
GRANT ALL ON ALL TABLES IN SCHEMA public TO :"bootstrap_role";
GRANT ALL ON ALL TABLES IN SCHEMA rls_internal TO :"bootstrap_role";
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO :"bootstrap_role";
GRANT ALL ON ALL FUNCTIONS IN SCHEMA public TO :"bootstrap_role";
GRANT ALL ON ALL FUNCTIONS IN SCHEMA rls_internal TO :"bootstrap_role";
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO PUBLIC;

COMMIT;
