-- TalentTrace PostgreSQL 16 Three-Role Least-Privilege Separation Script (Hardened)
-- IMPORTANT:
--   1. Execute ONLY as `postgres` via `psql` with explicit password variables:
--        psql -U postgres -h 127.0.0.1 -p 5432 -d <target_db> ^
--             -v owner_password="<SECRET>" -v app_password="<SECRET>" -v dba_password="<SECRET>" ^
--             -f services/core-api/tenants/postgres_role_separation.sql
--   2. Take and verify a pg_dump custom backup before running against live `talenttrace`.
--   3. Never embed or log real passwords in SQL files, terminal output, or git.

\set ON_ERROR_STOP on

\if :{?owner_password}
\else
\echo 'ERROR: Missing required psql variable: -v owner_password=...'
\quit 2
\endif

\if :{?app_password}
\else
\echo 'ERROR: Missing required psql variable: -v app_password=...'
\quit 2
\endif

\if :{?dba_password}
\else
\echo 'ERROR: Missing required psql variable: -v dba_password=...'
\quit 2
\endif

\if :{?bootstrap_role}
\else
\set bootstrap_role talenttrace_user
\endif

SELECT current_database() AS active_db \gset

BEGIN;

SELECT set_config('tt_cutover.bootstrap_role', :'bootstrap_role', true);
SELECT set_config('tt_cutover.owner_pw', :'owner_password', true);
SELECT set_config('tt_cutover.app_pw', :'app_password', true);
SELECT set_config('tt_cutover.dba_pw', :'dba_password', true);

-- B1: Validate target database, passwords (non-empty, >=16 chars, no placeholders, pairwise distinct),
--     and idempotently provision the 3 least-privilege non-superuser roles without logging secrets.
DO $$
DECLARE
    v_db text := current_database();
    v_bootstrap text := current_setting('tt_cutover.bootstrap_role', true);
    v_owner_pw text := NULLIF(current_setting('tt_cutover.owner_pw', true), '');
    v_app_pw text := NULLIF(current_setting('tt_cutover.app_pw', true), '');
    v_dba_pw text := NULLIF(current_setting('tt_cutover.dba_pw', true), '');
    v_label text;
    v_pw text;
    v_roles text[] := ARRAY['talenttrace_owner', 'talenttrace_app', 'talenttrace_dba'];
    v_pws text[];
    i integer;
BEGIN
    IF v_db IN ('postgres', 'template0', 'template1') THEN
        RAISE EXCEPTION 'Refusing to run role separation against system database "%".', v_db;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_bootstrap) THEN
        RAISE EXCEPTION 'Expected bootstrap role "%" does not exist.', v_bootstrap;
    END IF;

    v_pws := ARRAY[v_owner_pw, v_app_pw, v_dba_pw];
    FOR i IN 1..3 LOOP
        v_label := v_roles[i];
        v_pw := v_pws[i];
        IF v_pw IS NULL OR length(btrim(v_pw)) < 16 OR v_pw <> btrim(v_pw) THEN
            RAISE EXCEPTION 'Password validation failed for role "%": must be >= 16 non-whitespace chars.', v_label;
        END IF;
        IF v_pw ~ '^<.*>$'
            OR v_pw ~* '(changeme|replace-with|placeholder|django-insecure|password|secret|test1234)'
        THEN
            RAISE EXCEPTION 'Password validation failed for role "%": placeholder or weak pattern rejected.', v_label;
        END IF;
    END LOOP;

    IF v_owner_pw = v_app_pw OR v_owner_pw = v_dba_pw OR v_app_pw = v_dba_pw THEN
        RAISE EXCEPTION 'Role passwords for owner, app, and dba must be pairwise distinct.';
    END IF;

    FOR i IN 1..3 LOOP
        v_label := v_roles[i];
        v_pw := v_pws[i];
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_label) THEN
            EXECUTE format(
                'CREATE ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT',
                v_label,
                v_pw
            );
        ELSE
            EXECUTE format(
                'ALTER ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT',
                v_label,
                v_pw
            );
        END IF;
    END LOOP;

    PERFORM set_config('tt_cutover.owner_pw', '', true);
    PERFORM set_config('tt_cutover.app_pw', '', true);
    PERFORM set_config('tt_cutover.dba_pw', '', true);
END
$$;

-- 2. Database & schema ownership transfer + bootstrap role isolation
ALTER DATABASE :"active_db" OWNER TO talenttrace_owner;
ALTER SCHEMA public OWNER TO talenttrace_owner;
ALTER SCHEMA rls_internal OWNER TO talenttrace_owner;

REVOKE ALL ON DATABASE :"active_db" FROM PUBLIC, :"bootstrap_role";
GRANT ALL ON DATABASE :"active_db" TO talenttrace_owner;
GRANT CONNECT, TEMP ON DATABASE :"active_db" TO talenttrace_app;
GRANT CONNECT ON DATABASE :"active_db" TO talenttrace_dba;

REVOKE ALL ON SCHEMA public FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
REVOKE ALL ON SCHEMA rls_internal FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
GRANT USAGE, CREATE ON SCHEMA public TO talenttrace_owner;
GRANT USAGE ON SCHEMA public TO talenttrace_app, talenttrace_dba;

-- Transfer all 27 tables + 9 sequences + 8 functions currently owned by bootstrap role
REASSIGN OWNED BY :"bootstrap_role" TO talenttrace_owner;

-- Explicit function ownership & search_path verification across all 8 functions
ALTER FUNCTION public.prevent_audit_event_mutation() OWNER TO talenttrace_owner;
ALTER FUNCTION public.prevent_audit_event_mutation() SET search_path = pg_catalog;
ALTER FUNCTION public.prevent_cross_tenant_m2m_competency_evidence() OWNER TO talenttrace_owner;
ALTER FUNCTION public.talenttrace_bind_rls_context(uuid, uuid, text, text) OWNER TO talenttrace_owner;
ALTER FUNCTION public.talenttrace_current_tenant_id() OWNER TO talenttrace_owner;
ALTER FUNCTION public.talenttrace_current_user_id() OWNER TO talenttrace_owner;
ALTER FUNCTION public.talenttrace_current_user_email() OWNER TO talenttrace_owner;
ALTER FUNCTION rls_internal.hmac_sha256_hex(text, text) OWNER TO talenttrace_owner;
ALTER FUNCTION rls_internal.verify_rls_signature() OWNER TO talenttrace_owner;

-- 3. B2: Revoke existing broad/PUBLIC grants before applying least-privilege ACLs
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
REVOKE ALL ON ALL TABLES IN SCHEMA rls_internal FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA rls_internal FROM PUBLIC, talenttrace_app, talenttrace_dba, :"bootstrap_role";

-- Runtime tables for `talenttrace_app` (SELECT, INSERT, UPDATE, DELETE only — NO TRUNCATE/REFERENCES/TRIGGER)
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
    public.accounts_user,
    public.accounts_user_groups,
    public.accounts_user_user_permissions,
    public.assessments_attempt,
    public.assessments_practical_assessment,
    public.assessments_question,
    public.auth_group,
    public.auth_group_permissions,
    public.auth_permission,
    public.competencies_history,
    public.competencies_skill_competency,
    public.competencies_skill_competency_evidence_artifacts,
    public.competencies_taxonomy,
    public.django_content_type,
    public.django_session,
    public.evidence_artifact,
    public.placements_drive,
    public.placements_drive_application,
    public.students_education_record,
    public.students_profile,
    public.tenants_institution,
    public.tenants_institution_invitation,
    public.tenants_institution_membership
TO talenttrace_app;

-- Audit ledger: strictly append-only INSERT + SELECT for runtime role
GRANT SELECT, INSERT ON TABLE public.audit_event TO talenttrace_app;

-- Migration ledger & Django admin log: read-only for runtime role
GRANT SELECT ON TABLE public.django_migrations TO talenttrace_app;
GRANT SELECT ON TABLE public.django_admin_log TO talenttrace_app;

-- Sequences
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO talenttrace_app;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO talenttrace_dba;

-- Function EXECUTE ACLs: only required RLS context entrypoints
GRANT EXECUTE ON FUNCTION
    public.talenttrace_bind_rls_context(uuid, uuid, text, text),
    public.talenttrace_current_tenant_id(),
    public.talenttrace_current_user_id(),
    public.talenttrace_current_user_email()
TO talenttrace_app;

GRANT EXECUTE ON FUNCTION
    public.talenttrace_current_tenant_id(),
    public.talenttrace_current_user_id(),
    public.talenttrace_current_user_email()
TO talenttrace_dba;

-- DBA read-only operational grants across all current public tables
GRANT SELECT ON ALL TABLES IN SCHEMA public TO talenttrace_dba;

-- B2: Default privileges for future Django migrations run by `talenttrace_owner`
-- NOTE: If a future migration introduces a new append-only `audit_*` table in `public`,
-- that migration must explicitly run `REVOKE UPDATE, DELETE, TRUNCATE ON TABLE <new_table> FROM talenttrace_app;`.
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    REVOKE ALL ON TABLES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO talenttrace_app;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    GRANT SELECT ON TABLES TO talenttrace_dba;

ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    REVOKE ALL ON SEQUENCES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO talenttrace_app;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    GRANT SELECT ON SEQUENCES TO talenttrace_dba;

ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
    REVOKE ALL ON TABLES FROM PUBLIC, talenttrace_app, talenttrace_dba;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
    REVOKE ALL ON SEQUENCES FROM PUBLIC, talenttrace_app, talenttrace_dba;
ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA rls_internal
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, talenttrace_app, talenttrace_dba;

COMMIT;
