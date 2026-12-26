# PostgreSQL 16 Verification & RLS Report

**Status:** `PASS` (PostgreSQL 16.15 live connectivity, composite FKs, M2M triggers, signed HMAC `SECURITY DEFINER` RLS context, append-only triggers, `sync_rls_signing_key`, and `50/50` automated tests verified)  
**Target Environment:** PostgreSQL `16.15` (`127.0.0.1:5432`, database `talenttrace`, current bootstrap role `talenttrace_user`)

---

## 1. Verified Database & Security Controls

- **Server & Database:** `PostgreSQL 16.15` on `127.0.0.1:5432`, database `talenttrace`.
- **Current Role:** `talenttrace_user` (`rolsuper = False`, `rolbypassrls = False`, `rolcreatedb = True`, `rolcanlogin = True`). Role-separation cutover to `talenttrace_owner` / `talenttrace_app` / `talenttrace_dba` is scripted in [POSTGRESQL_ROLE_SEPARATION_REPORT.md](POSTGRESQL_ROLE_SEPARATION_REPORT.md) and awaits operator approval.
- **Transaction & Middleware Safety:**
  - `ATOMIC_REQUESTS = True`, `CONN_MAX_AGE = 60`, `CONN_HEALTH_CHECKS = True` ([config/settings.py](../../services/core-api/config/settings.py)).
  - `TenantRlsContextMiddleware` wraps PostgreSQL requests inside `transaction.atomic()` ([tenants/middleware.py](../../services/core-api/tenants/middleware.py)).
  - `set_db_tenant_context()` and `set_db_user_context()` fail explicitly with `TransactionManagementError` if called outside an active PostgreSQL transaction ([tenants/rls.py](../../services/core-api/tenants/rls.py)).
- **Cryptographic RLS Context Trust (`tenants/migrations/0004_signed_rls_context_trust.py`):**
  - Schema `rls_internal` (`REVOKE ALL FROM PUBLIC`) + `rls_internal.context_keys`.
  - Pure-SQL RFC-2104 `rls_internal.hmac_sha256_hex` and `SECURITY DEFINER` (`SET search_path = pg_catalog, rls_internal, public`) binder/verifiers binding `tenant_id`, `user_id`, `user_email`, `pg_backend_pid()`, and `transaction_timestamp()`.
- **Relational Integrity & Immutability Triggers:**
  - **10** `NOT DEFERRABLE` composite foreign keys `(institution_id, <fk>_id)` verified in `pg_constraint`.
  - `trg_m2m_competency_evidence_same_tenant` (`BEFORE INSERT OR UPDATE ON competencies_skill_competency_evidence_artifacts`) active (`tgenabled = 'O'`).
  - `trg_audit_event_immutable` (`BEFORE UPDATE OR DELETE ON audit_event`) active (`tgenabled = 'O'`).

---

## 2. Live PostgreSQL Row-Level Security (RLS) Verification

Verified directly via `pg_class` (`relrowsecurity = true` AND `relforcerowsecurity = true`) on all **15** tenant-scoped tables:
- `tenants_institution_membership`, `tenants_institution_invitation`
- `students_profile`, `students_education_record`
- `evidence_artifact`
- `competencies_taxonomy`, `competencies_skill_competency`, `competencies_skill_competency_evidence_artifacts`, `competencies_history`
- `assessments_practical_assessment`, `assessments_question`, `assessments_attempt`
- `placements_drive`, `placements_drive_application`
- `audit_event`

---

## 3. Automated Test Matrix Against PostgreSQL 16

Commands executed inside `services/core-api`:

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py test --settings=config.settings_test -v 2
```

- **PostgreSQL 16 (`test_talenttrace`):** **`50` tests run (`50 PASSED`, `0 FAILED`, `0 SKIPPED`, `95.106s`)**.
  - Includes **`14` PostgreSQL RLS, relational, transaction, HMAC, admin, and concurrency tests** in [tenants/test_postgres_rls.py](../../services/core-api/tenants/test_postgres_rls.py) plus **`13` role-separation, credential-routing, and `sync_rls_signing_key` tests** in [tenants/test_role_separation.py](../../services/core-api/tenants/test_role_separation.py):
    - Role flags & `FORCE ROW LEVEL SECURITY` on all 15 tables
    - Cross-tenant single-table SQL/ORM isolation (`SELECT`, `UPDATE`, `DELETE`, `INSERT`)
    - Cross-tenant Foreign-Key poisoning denial across 7 child models (`10` composite FKs + `WITH CHECK` + `ON DELETE SET NULL`)
    - Cross-tenant M2M attachment denial (`SkillCompetency.evidence_artifacts` dual-side RLS + trigger)
    - Unsigned GUC overwrite denial (`set_config`), forged HMAC rejection (`SQLSTATE 42501`), and `pg_temp` `search_path` hijack resistance
    - Nested savepoint + rollback tenant restoration
    - Non-atomic `set_db_tenant_context()` / `set_db_user_context()` `TransactionManagementError` enforcement (`TransactionTestCase`)
    - Reused persistent connection committed-transaction non-leakage & `TenantRlsContextMiddleware` transaction wrapping (`TransactionTestCase`)
    - Concurrent 4-thread multi-tenant isolation (`ThreadPoolExecutor`)
    - Default-disabled `/admin/` (`404`) & superuser-only admin class checks
- **SQLite Compatibility (`config.settings_test`):** **`50` tests discovered (`32 PASSED`, `18 skipped` PostgreSQL-specific tests, `66.020s`)**.
- **Demo Seeding:** `manage.py seed_demo` succeeded cleanly against live `talenttrace` with all migrations applied (`System check identified no issues (0 silenced)`).
