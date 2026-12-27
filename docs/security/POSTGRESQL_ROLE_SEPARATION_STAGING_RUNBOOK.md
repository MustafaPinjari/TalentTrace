# PostgreSQL Three-Role Least-Privilege Cutover — Staging Validation & Operator Runbook

> **Execution Guardrail:** Live database role/ownership changes on `127.0.0.1:5432` remain **NOT EXECUTED** without explicit operator authorization. PostgreSQL 19 on port `5433` must NEVER be modified.

## 1. Roles Overview

| Role | Privileges | Purpose |
|---|---|---|
| `talenttrace_owner` | Owns schemas, tables, sequences, views, RLS policies, security functions; `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS` | Schema migrations (`manage.py migrate`), RLS policy management, `sync_rls_signing_key` |
| `talenttrace_app` | Runtime DML (`SELECT/INSERT/UPDATE/DELETE` on app tables; append-only `INSERT/SELECT` on `audit_event` & `evidence_revision`; `USAGE/SELECT` on sequences) | Django runtime queries & background workers under HMAC-signed `SET LOCAL` tenant context |
| `talenttrace_dba` | Break-glass read/maintenance role without bypassing RLS unless explicitly escalated by superuser during incident | Diagnostics, `pg_stat_statements`, vacuum/analyze |

## 2. Pre-Cutover Mandatory Checks (Staging / Isolated Disposable DB)

1. Take and verify a custom-format PostgreSQL backup before touching staging/production:
```powershell
& "C:\Program Files\PostgreSQL\16\bin\pg_dump.exe" -U postgres -h 127.0.0.1 -p 5432 -Fc -d talenttrace -f "$env:TEMP\talenttrace_pre_cutover.dump"
& "C:\Program Files\PostgreSQL\16\bin\pg_restore.exe" -l "$env:TEMP\talenttrace_pre_cutover.dump" | Select-Object -First 20
```
2. Provision strong, non-placeholder, pairwise-distinct >= 16-char secrets for `owner_password`, `app_password`, and `dba_password`, plus an independent `TALENTTRACE_RLS_SIGNING_KEY`.
3. Execute `services/core-api/tenants/postgres_role_separation.sql` as `postgres` on the **disposable staging database first** (`ON_ERROR_STOP on`):
```powershell
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_staging `
  -v owner_password="<OWNER_SECRET>" -v app_password="<APP_SECRET>" -v dba_password="<DBA_SECRET>" `
  -f services/core-api/tenants/postgres_role_separation.sql
```
4. Synchronize the DB RLS HMAC signing key into PostgreSQL using the migration role (`talenttrace_owner`):
```powershell
$env:POSTGRES_MIGRATION_USER = "talenttrace_owner"
$env:POSTGRES_MIGRATION_PASSWORD = "<OWNER_SECRET>"
services\core-api\.venv\Scripts\python.exe services\core-api\manage.py sync_rls_signing_key --check-only
services\core-api\.venv\Scripts\python.exe services\core-api\manage.py sync_rls_signing_key
```

## 3. Post-Cutover Verification Checklist

- Confirm `SELECT rolname, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname LIKE 'talenttrace_%';` shows `f` for all 4 flags across all 3 roles.
- Confirm runtime role `talenttrace_app` fails on `UPDATE audit_event`, `DELETE FROM audit_event`, `CREATE TABLE test_x(id int)`, and `ALTER TABLE`.
- Confirm all tenant-scoped tables retain `relrowsecurity = true` and `relforcerowsecurity = true`.
- Confirm future migrations run under `POSTGRES_MIGRATION_USER=talenttrace_owner` succeed and keep default ACLs intact for `talenttrace_app`.

## 4. Rollback Procedure

Execute `services/core-api/tenants/postgres_role_separation_rollback.sql` cleanly in a single transaction to restore bootstrap ownership and revoke role grants cleanly:
```powershell
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace_staging `
  -v bootstrap_role="talenttrace_user" `
  -f services/core-api/tenants/postgres_role_separation_rollback.sql
```
