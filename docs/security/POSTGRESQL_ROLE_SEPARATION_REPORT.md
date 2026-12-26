# PostgreSQL 16 Three-Role Least-Privilege Separation Plan & Pre-Cutover Runbook

**Target Database:** PostgreSQL `16.15` (`127.0.0.1:5432`, database `talenttrace`)  
**Current Execution State:** `BLOCKERS_B1_TO_B5_RESOLVED_READY_FOR_OPERATOR_APPROVAL` *(Live `talenttrace` roles, privileges, and `.env` remain untouched until operator approval)*

---

## 1. Blocker Resolution Summary (B1–B5)

| Blocker | Previous Gap | Implemented Fix | Artifact |
|---|---|---|---|
| **B1 — Password Safety** | Literal `<OWNER_PASSWORD>` placeholders in SQL | Mandatory `psql` variable checks (`\if :{?owner_password}` etc.) + in-transaction PL/pgSQL validation enforcing `>= 16` chars, rejecting placeholders/weak patterns (`<...>`, `changeme`, `replace-with`, `django-insecure`, `password`, `secret`), enforcing pairwise-distinct passwords, never logging secrets, and clearing cutover GUCs (`tt_cutover.*`). | [postgres_role_separation.sql](../../services/core-api/tenants/postgres_role_separation.sql) |
| **B2 — Default Privileges & Function ACLs** | Missing default `REVOKE EXECUTE ON FUNCTIONS` and missing `talenttrace_dba` default `SELECT`; broad `PUBLIC` DB access | Explicitly revokes `PUBLIC` & bootstrap role grants across DB/schemas/tables/sequences/functions; grants `EXECUTE` strictly to required RLS entrypoints (`talenttrace_bind_rls_context`, `talenttrace_current_*`); configures `ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner` in both `public` and `rls_internal` (`REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC` and DBA `SELECT` defaults). | [postgres_role_separation.sql](../../services/core-api/tenants/postgres_role_separation.sql) |
| **B3 — Signing-Key Lifecycle** | Referenced `sync_rls_signing_key` did not exist | Implemented `python manage.py sync_rls_signing_key` supporting initial provisioning, key rotation (`--key` / `TALENTTRACE_RLS_SIGNING_KEY`), `--verify-only`, `--require-explicit-env`, entropy/placeholder validation, non-secret `key_id` SHA-256 fingerprint output, HMAC round-trip probe, and runtime ACL check on `rls_internal.context_keys`. | [sync_rls_signing_key.py](../../services/core-api/tenants/management/commands/sync_rls_signing_key.py) |
| **B4 — Credential Separation** | Only single `POSTGRES_USER` / `POSTGRES_PASSWORD` supported | Added `resolve_postgres_credentials()` supporting `POSTGRES_MIGRATION_USER`/`PASSWORD` (`migrate`, `makemigrations`, `squashmigrations`, `sync_rls_signing_key`), `POSTGRES_TEST_USER`/`PASSWORD` (`test`), and runtime `POSTGRES_USER`/`PASSWORD` (`talenttrace_app` with `NOCREATEDB`) while preserving single-credential local dev. Distinct roles never reuse runtime passwords. | [config/settings.py](../../services/core-api/config/settings.py) |
| **B5 — Rollback Symmetry** | Rollback omitted default ACL cleanup and runtime/DBA `REVOKE ALL` | Rollback script now validates target DB, idempotently reverts all `ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner` rules, revokes all DB/schema/table/sequence/function privileges and role memberships from `talenttrace_app` & `talenttrace_dba`, reassigns ownership back, and restores `public` / `rls_internal` baseline ACLs. | [postgres_role_separation_rollback.sql](../../services/core-api/tenants/postgres_role_separation_rollback.sql) |

---

## 2. Live Object Ownership Inventory & Role Architecture

- **Objects Currently Owned by `talenttrace_user` (Verified on `talenttrace`):** `27` tables (`26` in `public`, `1` `rls_internal.context_keys`), `9` sequences in `public`, `8` functions (`6` in `public`, `2` in `rls_internal`), `2` schemas (`rls_internal` owned by `talenttrace_user`; `public` owned by `pg_database_owner` with `talenttrace_user=UC`), and `2` active triggers (`trg_audit_event_immutable`, `trg_m2m_competency_evidence_same_tenant`).
- **Separated Roles (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT`):**
  - `talenttrace_owner`: Owns database, schemas, all tables/sequences/functions/triggers/RLS policies; runs `migrate` and `sync_rls_signing_key`.
  - `talenttrace_app`: Runtime Django/Celery/`seed_demo` role (`CONNECT, TEMP`, `USAGE` on `public`, DML on `23` runtime tables, `SELECT, INSERT`-only on `audit_event`, `SELECT`-only on `django_migrations` & `django_admin_log`, `USAGE, SELECT` on sequences, `EXECUTE` on the `4` `talenttrace_*` RLS functions, **zero** `rls_internal` privileges).
  - `talenttrace_dba`: Read-only inspection role (`CONNECT`, `USAGE` on `public`, `SELECT` on `public` tables/sequences, `EXECUTE` on the `3` `talenttrace_current_*` read-only RLS getters).

---

## 3. Signing-Key Rotation & Recovery Procedures

### Initial Provisioning / Planned Rotation
1. Generate an independent 256-bit secret in memory (never commit to git):
   ```powershell
   services\core-api\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   ```
2. Update `TALENTTRACE_RLS_SIGNING_KEY` in the deployment secret store / `.env`.
3. Run as migration owner (`POSTGRES_MIGRATION_USER=talenttrace_owner`):
   ```powershell
   Set-Location services\core-api
   .\.venv\Scripts\python.exe manage.py sync_rls_signing_key --require-explicit-env
   ```
4. Restart Core API / Celery workers so processes pick up the updated `TALENTTRACE_RLS_SIGNING_KEY`. Verify runtime sync:
   ```powershell
   .\.venv\Scripts\python.exe manage.py sync_rls_signing_key --verify-only --require-explicit-env
   ```

### Emergency Recovery (Key Drift / `SQLSTATE 42501`)
If runtime logs show `Invalid cryptographic RLS context signature` (`key_id` mismatch between app env and `rls_internal.context_keys`):
1. Confirm app `TALENTTRACE_RLS_SIGNING_KEY` matches the target secret.
2. Execute `manage.py sync_rls_signing_key --require-explicit-env` with `POSTGRES_MIGRATION_USER=talenttrace_owner`.
3. Verify `--verify-only` passes without echoing secrets (`key_id=<12-hex>; runtime role 'talenttrace_app' verified denied on rls_internal.context_keys`).

---

## 4. Rollback Dependencies & Failure Conditions

- **Dependencies:** `postgres_role_separation_rollback.sql` requires execution as `postgres` (superuser), must NOT run against `postgres`/`template0`/`template1`, and requires `bootstrap_role` (default `talenttrace_user`) to still exist.
- **Role Retention vs Removal:** Rollback restores full ownership to `bootstrap_role` and revokes all privileges from `talenttrace_app`/`talenttrace_dba`, while retaining the empty `talenttrace_owner`, `talenttrace_app`, and `talenttrace_dba` cluster role accounts so multi-database clusters are not broken. If dropping those roles later, first run `DROP OWNED BY` only on decommissioned databases.
- **Known Migration Dependency:** If future migrations create new `audit_*` tables in `public`, those migrations must explicitly execute `REVOKE UPDATE, DELETE, TRUNCATE ON TABLE <new_audit_table> FROM talenttrace_app;` because schema default privileges grant table DML to `talenttrace_app`.

---

## 5. Backup & Temporary-Database Restore Validation Procedure (PowerShell)

Run as `postgres` on `127.0.0.1:5432` **before** executing live role separation (note `FORCE ROW LEVEL SECURITY` requires `postgres` or `BYPASSRLS` snapshot credentials for complete `pg_dump` exports):

```powershell
# 1. Create custom-format backup from live talenttrace (read-only on source)
$PgBin = "C:\Program Files\PostgreSQL\16\bin"
$BackupFile = "services\core-api\talenttrace_pre_role_split.dump"
& "$PgBin\pg_dump.exe" -U postgres -h 127.0.0.1 -p 5432 -Fc -f $BackupFile talenttrace

# 2. List backup TOC & confirm tenant TABLE DATA entries exist
& "$PgBin\pg_restore.exe" --list $BackupFile | Select-String "TABLE DATA"

# 3. Restore into a separate temporary database (never live talenttrace)
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE talenttrace_backup_verify;"
& "$PgBin\pg_restore.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify --no-owner --role=talenttrace_user $BackupFile

# 4. Verify restored data, triggers, and RLS tables inside temporary database
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify -c "SELECT (SELECT count(*) FROM tenants_institution) AS institutions, (SELECT count(*) FROM students_profile) AS students, (SELECT count(*) FROM audit_event) AS audits;"
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify -c "SELECT count(*) AS forced_rls_tables FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relrowsecurity AND c.relforcerowsecurity;"

# 5. Confirm original live talenttrace remained untouched, then drop temporary DB when finished
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace -c "SELECT datname, pg_get_userbyid(datdba) FROM pg_database WHERE datname='talenttrace';"
# & "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d postgres -c "DROP DATABASE talenttrace_backup_verify;"
```

### Disposable-Database Role Separation Verification (Optional Pre-Cutover Dry Run on `talenttrace_backup_verify`)
```powershell
# Run forward -> runtime/audit/RLS checks -> rollback -> re-run forward on the disposable DB ONLY
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify -v owner_password="$OwnerPw" -v app_password="$AppPw" -v dba_password="$DbaPw" -f "services\core-api\tenants\postgres_role_separation.sql"
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify -f "services\core-api\tenants\postgres_role_separation_rollback.sql"
& "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_backup_verify -v owner_password="$OwnerPw" -v app_password="$AppPw" -v dba_password="$DbaPw" -f "services\core-api\tenants\postgres_role_separation.sql"
```

---

## 6. Exact Pre-Cutover Execution Checklist (Live `talenttrace`, Awaiting Approval)

1. **Pre-Cutover Backup:** Complete Section 5 Steps 1–4 and verify `talenttrace_backup_verify` row counts match `talenttrace`.
2. **Generate Credentials in PowerShell Session (Never Commit):**
   - Generate 3 distinct 24+ byte passwords (`$OwnerPw`, `$AppPw`, `$DbaPw`) and 1 distinct 256-bit `TALENTTRACE_RLS_SIGNING_KEY` (`$RlsKey`).
3. **Execute Role Separation as `postgres`:**
   ```powershell
   & "$PgBin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace -v owner_password="$OwnerPw" -v app_password="$AppPw" -v dba_password="$DbaPw" -f "services\core-api\tenants\postgres_role_separation.sql"
   ```
4. **Update `services/core-api/.env`:**
   - Set `POSTGRES_USER=talenttrace_app` and `POSTGRES_PASSWORD=$AppPw`
   - Set `POSTGRES_MIGRATION_USER=talenttrace_owner` and `POSTGRES_MIGRATION_PASSWORD=$OwnerPw`
   - Provision test role (`CREATEDB`, `NOCREATEROLE`, `NOSUPERUSER`, `NOBYPASSRLS`) via `POSTGRES_TEST_USER` / `POSTGRES_TEST_PASSWORD` (only on CI/staging/dev; omit on production)
   - Set `TALENTTRACE_RLS_SIGNING_KEY=$RlsKey`
5. **Sync Signing Key & Verify Runtime ACL Denial:**
   ```powershell
   Set-Location services\core-api
   .\.venv\Scripts\python.exe manage.py sync_rls_signing_key --require-explicit-env
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py seed_demo
   ```
6. **Verify Negative Privileges as `talenttrace_app` (`psql -U talenttrace_app -d talenttrace`):**
   - Confirm failure on: `ALTER TABLE public.students_profile NO FORCE ROW LEVEL SECURITY;`, `UPDATE public.audit_event SET summary='x';`, `DELETE FROM public.audit_event;`, `SELECT * FROM rls_internal.context_keys;`, `CREATE TABLE public.rogue(id int);`.
   - Confirm `SELECT count(*) FROM pg_tables WHERE schemaname IN ('public','rls_internal') AND tableowner <> 'talenttrace_owner';` returns `0`.
7. **Lock Bootstrap Role (`postgres`):**
   ```sql
   ALTER ROLE talenttrace_user NOLOGIN NOCREATEDB;
   ```
