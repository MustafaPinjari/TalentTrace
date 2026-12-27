# TalentTrace — Backup, Restore & Disaster Recovery Runbook (Phase 6.3)

## 1. Recovery Objectives

| Tier / Data Store | RPO Target | RTO Target | Primary Mechanism |
|---|---|---|---|
| **PostgreSQL 16 (`talenttrace`)** | **≤ 5 minutes** (with PITR WAL archiving in production) / **24h** local snapshot | **≤ 30 minutes** | `pg_dump -Fc` daily full dump + continuous WAL archive (`archive_mode = on`) |
| **Evidence Object Storage** | **≤ 1 hour** (multi-AZ / cross-region replication in S3/GCS) | **≤ 60 minutes** | Bucket versioning + cross-region replication; SHA-256 integrity verification (`verify_evidence_storage`) |
| **Redis Queue / Cache** | **Ephemeral hint only** | **≤ 5 minutes** | Durable PostgreSQL `ops_background_job` remains system of record (`FOR UPDATE SKIP LOCKED`) |

---

## 2. Backup Storage & Encryption Checklist

- Store `.dump` archives in an encrypted private bucket or offline vault (`SSE-KMS` / BitLocker / GPG) with Object Lock retention (`>= 30 days`).
- Never store backups inside web-accessible `public/` or Git repositories.
- Store `TALENTTRACE_RLS_SIGNING_KEY`, `DJANGO_SECRET_KEY`, and MFA encryption material in an external secret manager separately from database dumps.

---

## 3. Automated Backup + Disposable Restore Verification (`scripts/backup_verify.ps1`)

Run the non-destructive backup/restore verification drill against PostgreSQL 16 (`127.0.0.1:5432`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts/backup_verify.ps1
```

What `scripts/backup_verify.ps1` proves safely without modifying the live `talenttrace` database:
1. Reads PostgreSQL 16 credentials from `services/core-api/.env` at runtime (never printing passwords or touching port `5433`).
2. Executes `pg_dump -Fc` to a timestamped `.dump` archive in `scripts/.backups/` (ignored by `.gitignore` or cleaned on verify).
3. Creates disposable database `talenttrace_dr_verify`.
4. Executes `pg_restore` into `talenttrace_dr_verify`.
5. Verifies row counts (`tenants_institution`, `accounts_user`, `students_profile`, `audit_event`, `badges_definition`) and confirms `FORCE ROW LEVEL SECURITY` (`relforcerowsecurity = true`) is preserved after restore.
6. Drops `talenttrace_dr_verify` cleanly and optionally removes the temporary dump archive (`-KeepDump` to retain).

---

## 4. Production Cutover Recovery Rollback

If a PostgreSQL schema migration or role-separation cutover requires rollback:
1. Stop `core-api`, `worker`, and write traffic.
2. Restore pre-cutover `.dump` into a verified clean database (`pg_restore --clean --if-exists`), OR run `services/core-api/tenants/postgres_role_separation_rollback.sql` inside an operator `psql` session.
3. Re-run `manage.py check`, `GET /api/v1/health/ready/`, and verify `AuditEvent` SHA-256 chain continuity (`AuditEvent.verify_chain()`).
