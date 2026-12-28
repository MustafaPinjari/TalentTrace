# Phase 13 Disaster Recovery & PostgreSQL 16 Backup Report

**Date:** 2026-12-28  
**Target Database:** `talenttrace` (`PostgreSQL 16.15` on `127.0.0.1:5432`)  
**Untouched Guardrail:** PostgreSQL 19 on port `5433` was NOT modified; `talenttrace_user` privileges and `postgres_role_separation.sql` were NOT executed without explicit DBA authorization.

---

## 1. Current PostgreSQL 16 Role Audit (`pg_roles`)

Observed read-only via `psycopg` and `scripts/phase9_preflight_audit.py`:

| Role | `rolsuper` | `rolbypassrls` | `rolcreatedb` | `rolcreaterole` | Notes |
|---|---|---|---|---|---|
| `postgres` | `true` | `true` | `true` | `true` | Cluster superuser (password held by DBA/operator, not stored in repo). |
| `talenttrace_user` | `false` | `false` | `true` | `false` | Current local dev owner role; subject to `38 FORCE ROW LEVEL SECURITY` tables. |
| `talenttrace_backup` | — | — | — | — | SQL prepared in [postgres_backup_role.sql](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/postgres_backup_role.sql), **not yet provisioned on server**. |
| `talenttrace_owner` / `_app` / `_dba` | — | — | — | — | Three-role cutover SQL prepared; **not yet executed on server**. |

---

## 2. Measured DR Verification Runs (`scripts/backup_verify.ps1`)

### Run A — Fail-Closed Guard Without `BYPASSRLS` (`-SchemaOnlyFallback` omitted)

```text
Role 'talenttrace_user' lacks BYPASSRLS required for full pg_dump across 38 FORCE RLS tables.
Provision talenttrace_backup via postgres_backup_role.sql or pass -SchemaOnlyFallback for DDL+RLS verification.
FIRST_EXIT=1
```

**Result:** Confirmed `scripts/backup_verify.ps1` refuses to silently emit an incomplete 0-row logical backup pretending to be a full data backup.

### Run B — Structural + RLS DDL Drill (Unencrypted)

```text
[DR PASS] Mode=SCHEMA_AND_RLS_ONLY (NOBYPASSRLS) | Archive=286445 bytes | Sha256=64e6068dcc1f | Encrypted=False | ForceRLS=38 | Triggers=2 | RLSFuncs=2 | Rows=[schema_only(0 rows)] | Elapsed=2.43s
```

### Run C — Structural + RLS DDL Drill (AES-256-CBC + PBKDF2 Encrypted)

```text
[DR PASS] Mode=SCHEMA_AND_RLS_ONLY (NOBYPASSRLS) | Archive=286445 bytes | Sha256=790277604618 | Encrypted=True | ForceRLS=38 | Triggers=2 | RLSFuncs=2 | Rows=[schema_only(0 rows)] | Elapsed=2.35s
```

**Verified Controls:**
- Backup archive integrity checksum (`SHA-256`) verified prior to `pg_restore`.
- Archive AES-256 encryption verified cleanly (`Encrypted=True`).
- Restored into disposable `talenttrace_dr_verify` database confirming **38 `FORCE RLS` tables**, **2 security triggers** (`trg_audit_event_immutable`, `trg_m2m_competency_evidence_same_tenant`), and **2 RLS helper functions** (`talenttrace_current_tenant_id`, `talenttrace_bind_rls_context`).
- Disposable `talenttrace_dr_verify` cleanly dropped post-verification (`[DR 5/5]`).

---

## 3. Honest Classification: Structural DR Verified vs. Full Data DR Pending DBA Provisioning

- **What IS proven:** Schema DDL, constraints, composite foreign keys, triggers, RLS policies, SHA-256 checksums, AES-256 archive encryption, and automated `pg_restore` pipeline execution in `~2.4s` on PostgreSQL 16.
- **What REMAINS PENDING (`BLOCKED_DBA_AUTHORIZATION`):** Live **full-row** `pg_dump -Fc` and restored row-count reconciliation across existing `talenttrace` tables cannot run until an authorized operator executes `postgres_backup_role.sql` as `postgres`:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d talenttrace -v backup_password="<STRONG_16_PLUS_CHAR_SECRET>" -f services/core-api/tenants/postgres_backup_role.sql
$env:POSTGRES_BACKUP_USER = "talenttrace_backup"
$env:POSTGRES_BACKUP_PASSWORD = "<STRONG_16_PLUS_CHAR_SECRET>"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\backup_verify.ps1 -EncryptPassphraseEnv "TALENTTRACE_BACKUP_AES_KEY"
```

*(Note: Never pass `-SchemaOnlyFallback` in staging/production backup pipelines; full data DR requires `canBypassRls = true` via the isolated `talenttrace_backup` role which has `REVOKE ALL ON SCHEMA rls_internal` so HMAC signing keys stay invisible to backups.)*
