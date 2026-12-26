# TalentTrace — Adversarial PostgreSQL Security & RLS Audit Report

**Audit Target:** `TalentTrace Core API` (`services/core-api`) & `PostgreSQL 16.15` (`127.0.0.1:5432`, DB `talenttrace`)  
**Assessed Role:** `talenttrace_user` (`rolsuper = false`, `rolbypassrls = false`, `rolcreatedb = true`)  
**Methodology:** Read-only catalog inspection (`pg_roles`, `pg_tables`, `pg_namespace`, `pg_proc`, `pg_policies`, `pg_trigger`, `pg_constraint`), source review across `tenants/`, `accounts/`, `audit/`, `students/`, `evidence/`, `competencies/`, `assessments/`, `placements/`, rollback-only verification probes (`transaction.set_rollback(True)`), followed by post-remediation live PostgreSQL 16 verification (`37/37` tests passing). Zero live development records or PostgreSQL role privileges were destructively modified.

---

## 1. Executive Summary

TalentTrace's initial Phase 1 PostgreSQL RLS deployment closed accidental single-table ORM leaks when HTTP requests entered DRF views under `ATOMIC_REQUESTS = True`. Initial adversarial inspection uncovered **6 security defects** (2 **CRITICAL**, 3 **HIGH**, 1 **MEDIUM**) and **5 test coverage gaps**.

**Remediation Status Update (See [RLS_REMEDIATION_IMPLEMENTATION_REPORT.md](RLS_REMEDIATION_IMPLEMENTATION_REPORT.md)):**
- **Phases 1, 2, 4, and 5 (`REMEDIATED & VERIFIED` on PostgreSQL 16):** Composite FKs (`10` constraints), M2M cross-tenant trigger + dual-side M2M RLS, hardened child `WITH CHECK` policies, transaction-wrapping `TenantRlsContextMiddleware`, non-atomic `TransactionManagementError` guards, `SECURITY DEFINER` HMAC-SHA256 signed context binding (`pg_backend_pid()` + `transaction_timestamp()`), default-disabled `/admin/` + superuser-only admin classes, and `14/14` PostgreSQL security tests (including `TransactionTestCase` and multi-threaded concurrency) are implemented and passing (`37/37` total Core API tests on PostgreSQL 16).
- **Phase 3 (`DESIGNED — AWAITING OPERATOR APPROVAL`):** Bootstrap role `talenttrace_user` still owns all 27 tables, 9 sequences, and 8 functions on live `talenttrace` pending operator approval of the backup and role-cutover scripts in [POSTGRESQL_ROLE_SEPARATION_REPORT.md](POSTGRESQL_ROLE_SEPARATION_REPORT.md).

---

## 2. Threat Model & Attack Surface

### Adversary Profiles Considered

1. **Malicious Tenant User (Low-Privilege Authenticated Client):** Attempts header/URL forgery (`X-Institution-Id`, `institution_id`), cross-tenant object IDs (IDOR), or cross-tenant FK/M2M payload references.
2. **Defective / Buggy Application Query Developer:** Writes a new ORM view or background task forgetting `.filter(institution_id=...)` or omitting `ATOMIC_REQUESTS` / `db_tenant_context()`.
3. **Compromised Worker / SQL Injection Attacker (`talenttrace_user` DB connection):** Achieves arbitrary SQL execution through the application's PostgreSQL connection.

### Inspected Attack Surface (15-Vector Evaluation)

| # | Vector | Observed Behavior / Verdict | Risk |
|---|---|---|---|
| 1 | Missing tenant context | Strict tables return `0` rows; `tenants_institution_membership` returns self rows only when `app.current_user_id` is set. | Mitigated |
| 2 | Malformed tenant UUID | `talenttrace_current_tenant_id()` catches `invalid_text_representation` and returns `NULL` -> `0` rows. | Mitigated |
| 3 | Nested savepoint switching | `db_tenant_context` restores `prev_tenant` only if `not connection.needs_rollback`; safe in normal flow, fragile if outer code catches `DatabaseError` inside atomic block without inner savepoint. | Low |
| 4 | Persistent pooled connections (`CONN_MAX_AGE = 60`) | Safe **when** inside `ATOMIC_REQUESTS = True` transaction; **broken** in middleware (`in_atomic_block = False`). | High |
| 5 | Concurrent cross-tenant requests | Separate DB connections hold separate transaction GUCs; untested in `tests`. | Unverified |
| 6 | Background jobs without context | Blocked (`0` rows / `WITH CHECK` fail) unless wrapped in `db_tenant_context` / `execute_for_tenant`. | Mitigated |
| 7 | **M2M cross-institution join** | **BYPASSED:** `comp_a.evidence_artifacts.add(ev_b)` succeeded under Inst A RLS context. | **HIGH** |
| 8 | **Cross-institution ForeignKey target** | **BYPASSED:** `DriveApplication(institution=inst_a, drive=drive_b, student=prof_b)` succeeded under Inst A RLS context. | **CRITICAL** |
| 9 | Direct raw SQL queries | Single-table cross-tenant reads/writes blocked unless attacker overrides GUC or alters table via role ownership. | High (Role) |
| 10–11 | Bulk ORM `.update()` / `.delete()` | Blocked by RLS on tenant tables (`0` rows) and by `AuditEventQuerySet` + trigger on `audit_event`. | Mitigated |
| 12 | Management commands & Django Admin | Non-`seed_demo` scripts & `/admin/` fail silently (`0` rows) without `db_tenant_context`. | Medium |
| 13 | Audit record modification/deletion | Blocked by `trg_audit_event_immutable` **while** trigger stays enabled; `talenttrace_user` owns `audit_event` so DDL `DISABLE TRIGGER` is permitted. | Critical (Role) |
| 14 | Tables without RLS | `accounts_user`, `tenants_institution`, `django_session`, `django_admin_log` hold global data; cross-tenant metadata remains readable if queried directly. | Medium |
| 15 | Views fetching before membership check | Tenant views put `HasPermissionCode` / `IsActiveTenantMember` in `permission_classes`, executing before `get_object_or_404`. Still relies on convention. | Low |

---

## 3. Detailed Security Findings

### Finding 1 — `CRITICAL`: Application Role Owns All Tables, Triggers & RLS Functions

- **Evidence (`pg_roles`, `pg_tables`, `pg_namespace`, `pg_proc` on `talenttrace`):**
  - `talenttrace_user`: `rolsuper=False, rolbypassrls=False, rolcreatedb=True`
  - Schema `public`: `talenttrace_user=UC` (`USAGE` + `CREATE`)
  - Every table (`tableowner = 'talenttrace_user'`) and all 4 PL/pgSQL functions (`prevent_audit_event_mutation`, `talenttrace_current_tenant_id`, `talenttrace_current_user_id`, `talenttrace_current_user_email` — `proowner = 'talenttrace_user'`, `proacl = None`) are owned by `talenttrace_user`.
- **Impact:** In PostgreSQL, **table/function ownership grants unrestricted DDL control**. Any SQL injection or compromised background process running on `talenttrace_user` can execute:
  - `ALTER TABLE students_profile NO FORCE ROW LEVEL SECURITY;`
  - `ALTER TABLE audit_event DISABLE TRIGGER trg_audit_event_immutable;`
  - `CREATE OR REPLACE FUNCTION talenttrace_current_tenant_id() ...` returning any victim institution UUID.
- **Recommended Remediation (Phase 3 Least-Privilege Split):**
  - Separate **3 PostgreSQL roles**:
    1. `talenttrace_owner` (`NOLOGIN` or dedicated migration-only credential, `NOCREATEDB`, `NOCREATEROLE`, `NOSUPERUSER`): owns schema objects, tables, RLS policies, and `SECURITY INVOKER` functions (`REVOKE CREATE ON SCHEMA public FROM PUBLIC, talenttrace_app`).
    2. `talenttrace_app` (runtime Django role: `LOGIN`, `NOCREATEDB`, `NOCREATEROLE`, `NOSUPERUSER`, `NOBYPASSRLS`): granted ONLY `SELECT, INSERT, UPDATE, DELETE` on application tables (only `SELECT, INSERT` on `audit_event`!), `EXECUTE` on tenant helper functions, and **zero** ownership / `ALTER` / `DROP` / `TRIGGER` / `TRUNCATE` privileges.
    3. `talenttrace_dba` (human DBA break-glass role): administrative backups and maintenance.

### Finding 2 — `CRITICAL`: Cross-Tenant Foreign-Key Poisoning Bypasses RLS

- **Affected Files:** `placements/models.py`, `evidence/models.py`, `competencies/models.py`, `assessments/models.py`, `students/models.py`, `tenants/migrations/0002_postgresql_rls_policies.py`.
- **Reproduction Proof (Executed in Rollback Probe on Live `talenttrace`):**
  Under `with db_tenant_context(inst_a.id):`
  ```python
  DriveApplication.objects.create(institution=inst_a, drive=drive_b, user=u_b, student=prof_b)
  ```
  Result: **`PROBE_2_CROSS_TENANT_FK_INSERT_ALLOWED: True`**.
- **Root Cause:** PostgreSQL internal foreign-key validation queries bypass RLS policies, single-column FKs (`drive_id`, `student_id`, `assessment_id`, `taxonomy_item_id`, `competency_id`) do not constrain `institution_id` equality, and table RLS `WITH CHECK` clauses only inspect `institution_id = talenttrace_current_tenant_id()`.
- **Recommended Remediation:**
  1. Add **composite `UniqueConstraint(fields=["institution", "id"])`** on parent tables (`PlacementDrive`, `StudentProfile`, `PracticalAssessment`, `CompetencyTaxonomy`, `SkillCompetency`, `EvidenceArtifact`) plus composite FKs / PostgreSQL `CHECK` or `WITH CHECK` RLS parent-tenant existence subqueries across all child tables (`DriveApplication`, `EvidenceArtifact`, `SkillCompetency`, `CompetencyHistory`, `AssessmentQuestion`, `AssessmentAttempt`, `EducationRecord`).
  2. Validate parent-object `institution_id == membership.institution_id` in Django serializers/views as defense-in-depth.

### Finding 3 — `HIGH`: Cross-Tenant M2M Attachment Bypass (`SkillCompetency.evidence_artifacts`)

- **Affected File:** `services/core-api/tenants/migrations/0002_postgresql_rls_policies.py` (lines 79–106).
- **Reproduction Proof (Executed in Rollback Probe):**
  Under `with db_tenant_context(inst_a.id):`
  ```python
  comp_a.evidence_artifacts.add(ev_b)  # ev_b belongs to inst_b!
  ```
  Result: **`PROBE_3_CROSS_TENANT_M2M_INSERT_ALLOWED: True`**.
- **Root Cause:** Policy `tenant_isolation_policy` on `competencies_skill_competency_evidence_artifacts` checks ONLY `c.institution_id = talenttrace_current_tenant_id()` on `skillcompetency_id` and omits verifying `evidenceartifact_id` belongs to the same active tenant.
- **Recommended Remediation:** Update the policy on `competencies_skill_competency_evidence_artifacts` to require **BOTH**:
  `EXISTS (SELECT 1 FROM competencies_skill_competency c WHERE c.id = skillcompetency_id AND c.institution_id = talenttrace_current_tenant_id()) AND EXISTS (SELECT 1 FROM evidence_artifact e WHERE e.id = evidenceartifact_id AND e.institution_id = talenttrace_current_tenant_id())`.

### Finding 4 — `HIGH`: `TenantRlsContextMiddleware` Executes Outside `ATOMIC_REQUESTS` Transaction

- **Affected File:** `services/core-api/tenants/middleware.py`, `services/core-api/config/settings.py`.
- **Reproduction Proof (`PROBE_1_MIDDLEWARE_IN_ATOMIC`):**
  Observed inside `TenantRlsContextMiddleware(get_response)`: `connection.in_atomic_block == False` and `get_db_tenant_context() == ''`.
- **Root Cause:** Django runs middleware **before** `BaseHandler.make_view_atomic()` begins the database transaction. Calling `set_config('app.current_user_id', ..., true)` (`is_local=True`) in autocommit mode discards the setting at statement completion.
- **Recommended Remediation:** Wrap non-atomic scopes cleanly or enforce `transaction.atomic()` inside a top-level request context (or keep all RLS GUC binding strictly inside atomic request/view execution and fail explicitly if `not connection.in_atomic_block` when setting tenant GUCs!). Add an explicit assertion/guard inside `set_db_tenant_context()` refusing silent no-op `SET LOCAL` outside an atomic transaction on PostgreSQL (`if not connection.in_atomic_block: raise TransactionManagementError(...)`).

### Finding 5 — `HIGH`: Runtime GUC Manipulation Risk (`app.current_tenant_id`)

- **Affected Files:** `services/core-api/tenants/rls.py`, `tenants/migrations/0002_postgresql_rls_policies.py`.
- **Reproduction Proof (`PROBE_4_GUC_FORGERY_SEES_INST_B_COUNT`):**
  Executed `SELECT set_config('app.current_tenant_id', '<inst_b>', true)` via cursor while inside Institution A context; `EvidenceArtifact.objects.filter(id=ev_b.id).exists()` returned **`True`**.
- **Recommendation:** `SET LOCAL` guarantees pooled connection hygiene, not immunity against arbitrary SQL injection. Keep zero raw SQL string interpolation in Django views, split DB ownership from runtime DML (Finding 1), and optionally validate GUC values via HMAC-signed session tokens or connection-level per-service credentials if external untrusted analytics consumers are ever introduced.

### Finding 6 — `MEDIUM`: Global Metadata Exposure (`django_admin_log`, `accounts_user`) & Django Admin Isolation

- **Affected Files:** `accounts/models.py`, `tenants/admin.py`, `config/settings.py`.
- **Detail:** `django_admin_log`, `accounts_user`, `tenants_institution`, and `django_session` intentionally have no tenant RLS for cross-institution authentication. However, `/admin/` opens ORM views without setting `app.current_tenant_id`, causing all 13 business tables to appear empty (or blocking inserts via `WITH CHECK`) even for legitimate Django Admin maintenance. Conversely, any SQL query reading `django_admin_log` can see `object_repr` summaries across institutions.
- **Recommended Remediation:** Disable `/admin/` in production or expose admin inspection strictly via tenant-scoped API governance endpoints (`/dashboard/admin/`) + audit views rather than raw Django Admin forms on `talenttrace_app`.

---

## 4. Phase 4 — Audit of Existing `tenants/test_postgres_rls.py` Tests

| Existing Test | Genuine Proof? | Identified Weakness / Missing Coverage |
|---|---|---|
| `test_role_privileges_and_forced_rls_enabled_on_all_tables` | **Partial** | Checks `rolsuper` and `rolbypassrls` on `talenttrace_user`, but fails to catch `rolcreatedb = True`, schema `CREATE`, and table/function ownership! |
| `test_cross_tenant_reads_updates_deletes_and_inserts_blocked_by_postgres` | **Partial** | Tests single-table mismatch (`institution_id`), **missing** cross-tenant FK references (`DriveApplication`) and M2M joins (`SkillCompetency.evidence_artifacts`). |
| `test_missing_or_malformed_tenant_context_exposes_zero_rows` | **Genuine** | Solid proof of fail-closed behavior on `NULL`/`''`/malformed GUCs. |
| `test_tenant_context_never_leaks_across_consecutive_transactions_or_tasks` | **Weak** | Runs inside `TestCase` (single outer transaction using savepoints), NOT a `TransactionTestCase` committing separate consecutive SQL transactions on the same reused pooled connection (`CONN_MAX_AGE = 60`). |
| `test_audit_trigger_blocks_update_and_delete_even_inside_active_tenant` | **Genuine** | Verifies `trg_audit_event_immutable`, though it does not highlight owner `DISABLE TRIGGER` capability. |
| `test_rbac_and_rls_work_together_on_http_requests` | **Partial** | Single sequential HTTP call; omits concurrent multi-tenant requests across threads (`ThreadPoolExecutor`) and omits middleware non-atomic verification (`in_atomic_block`). |

### Missing Tests to Add (After Fix Approval)
1. Cross-tenant FK `WITH CHECK` denial test (`DriveApplication`, `AssessmentAttempt`, `EvidenceArtifact`, `SkillCompetency`).
2. Cross-tenant M2M denial test (`comp_a.evidence_artifacts.add(ev_b)` rejected by PostgreSQL RLS).
3. `TransactionTestCase` verifying two consecutive **committed** transactions on a reused `CONN_MAX_AGE` connection do not leak `app.current_tenant_id` or `app.current_user_id`.
4. Multi-threaded concurrency test running Institution A and Institution B HTTP/DB queries simultaneously.
5. `set_db_tenant_context()` assertion test ensuring calling it outside `transaction.atomic()` raises an error rather than silently failing in autocommit.

---

## 5. Final Security Assessment

- **Current Verdict:** **Remediation Phases 1, 2, 4, and 5 Verified (`STAGING_HARDENED`); `READY_FOR_PRODUCTION_REVIEW` Blocked Pending Operator Execution of Phase 3 Role Cutover (`talenttrace_owner` / `talenttrace_app` / `talenttrace_dba`) + Production Hosting Controls.**
- Cross-tenant FK poisoning, M2M attachment bypasses, middleware autocommit GUC loss, unsigned GUC overwrites, and exposed `/admin/` routes are now fixed and covered by `14` passing PostgreSQL RLS & concurrency tests (`37/37` Core API suite PASS on PostgreSQL 16).
- Remaining primary DB privilege risk is **Finding 1 (`talenttrace_user` ownership)** until the operator executes the pre-cutover backup and [postgres_role_separation.sql](../../services/core-api/tenants/postgres_role_separation.sql).
