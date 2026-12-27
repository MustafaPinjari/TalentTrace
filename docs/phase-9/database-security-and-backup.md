# Phase 9 — Production Database Security & Backup Operations

## 1. PostgreSQL Three-Role Separation

Prepared (not yet executed against live `talenttrace` database without explicit operator window):
- [postgres_role_separation.sql](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/postgres_role_separation.sql)
- [postgres_role_separation_rollback.sql](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/postgres_role_separation_rollback.sql)
- Non-destructive preflight audit script: [phase9_preflight_audit.py](file:///C:/Users/mustafa/Desktop/TalentTrace/scripts/phase9_preflight_audit.py)

Target role boundaries:
- `talenttrace_owner`: Owns schema objects, runs Django migrations, owns `SECURITY DEFINER` RLS functions and `rls_internal.context_keys`.
- `talenttrace_app`: Runtime role with `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT`, minimum table CRUD privileges, and `INSERT/SELECT` only on `audit_event`.
- `talenttrace_dba`: Restricted break-glass administrative read/inspect role.

PostgreSQL 19 (port `5433`) remains strictly untouched.

## 2. Dedicated Backup Role & Encrypted DR Drill

- Provisioning & rollback: [postgres_backup_role.sql](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/postgres_backup_role.sql) and [postgres_backup_role_rollback.sql](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/postgres_backup_role_rollback.sql)
- `talenttrace_backup` carries `BYPASSRLS` strictly to perform consistent `pg_dump -Fc` snapshots across 38 `FORCE ROW LEVEL SECURITY` tables, with `CONNECTION LIMIT 4` and **explicitly revoked** permissions on `rls_internal` and `rls_internal.context_keys` so HMAC context keys are never readable by backups.
- Automation script: [backup_verify.ps1](file:///C:/Users/mustafa/Desktop/TalentTrace/scripts/backup_verify.ps1)
  - Supports SHA-256 manifest verification, optional AES-256 encryption (`-EncryptPassphraseEnv`), retention pruning (`-RetentionDays`), and row-count assertions on `tenants_institution`, `students_studentprofile`, `evidence_evidenceartifact`, `assessments_assessmentattempt`, `badges_studentbadgeaward`, and `audit_auditevent` inside disposable `$TempDb`.

## 3. Secret Rotation & Production Cookie/Header Hardening

- Secret validator & overlay generator (never prints or overwrites `.env`): [rotate_secrets.py](file:///C:/Users/mustafa/Desktop/TalentTrace/scripts/rotate_secrets.py)
- Staging/production environment template: [services/core-api/.env.production.example](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/.env.production.example)
- Deployment security checks (`manage.py check --deploy`): [tenants/checks.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/checks.py) enforces `DEBUG=False`, 32+ char non-placeholder `SECRET_KEY`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `TALENTTRACE_DISABLE_DEMO_LOGIN=True`, and PostgreSQL `sslmode=require|verify-ca|verify-full`.

## 4. Demo Login Enforcement

- Server route `/api/demo-login` ([route.ts](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/web/src/app/api/demo-login/route.ts)) returns `HTTP 403` when `TALENTTRACE_DISABLE_DEMO_LOGIN=true`.
- Setting `NEXT_PUBLIC_DISABLE_DEMO_LOGIN=true` also removes the **Dummy Login** button from [LoginScreen.tsx](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/web/src/features/authentication/LoginScreen.tsx).
- Plaintext demo passwords never appear in browser JS or DOM.
