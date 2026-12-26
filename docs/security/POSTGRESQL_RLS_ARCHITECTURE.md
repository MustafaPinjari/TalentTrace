# PostgreSQL Row-Level Security (RLS) Architecture & Policy Matrix

**Database Engine:** PostgreSQL 16.15 (`127.0.0.1:5432`, database `talenttrace`)  
**Application Role:** `talenttrace_user` (`rolsuper = false`, `rolbypassrls = false`, `rolcanlogin = true`)

---

## 1. Threat Model & Design Principles

TalentTrace enforces defense-in-depth multi-tenant isolation:
1. **Application Layer (RBAC + Scoping):** `resolve_verified_membership()`, `HasPermissionCode`, and `scope_queryset_for_membership()`.
2. **Database Layer (PostgreSQL RLS):** Even if a future ORM query omits `.filter(institution_id=...)` or a developer writes raw SQL, PostgreSQL rejects reads and writes outside the transaction's verified tenant context.

### Threat Mitigations

| Threat | Mitigation |
|---|---|
| **Table-Owner Bypass** | `talenttrace_user` owns all application tables. Every tenant-scoped table enables BOTH `ENABLE ROW LEVEL SECURITY` AND **`FORCE ROW LEVEL SECURITY`** so `talenttrace_user` never bypasses policies. |
| **Connection Pooling Leakage (`CONN_MAX_AGE = 60`)** | All tenant/user GUCs (`app.current_tenant_id`, `app.current_user_id`) use **`SET LOCAL`** (`set_config(..., ..., true)`) paired with `ATOMIC_REQUESTS = True` / `transaction.atomic()`, automatically clearing state on commit or rollback. |
| **Client-Supplied Header/Payload Injection** | No HTTP header or payload sets DB session variables directly. `set_db_tenant_context()` runs strictly inside server-side `resolve_verified_membership()` (verified against active DB memberships) or explicit internal `db_tenant_context()` worker blocks. |
| **Missing / Malformed Tenant Context** | `talenttrace_current_tenant_id()` safely converts empty or malformed values to `NULL`; `institution_id = NULL` evaluates to `UNKNOWN`, returning 0 rows and blocking all writes (`WITH CHECK`). |
| **Pre-Tenant Login / Membership Discovery** | `EmailLoginView`, `CurrentUserProfileView`, and `MyInstitutionsListView` set `app.current_user_id` (`SET LOCAL`) so `tenants_institution_membership` `SELECT` returns strictly self-owned rows without exposing other users or requiring cross-tenant reads on business tables. |
| **Privilege Escalation via DB Role** | `talenttrace_user` holds `rolsuper = false` and `rolbypassrls = false`. Schema DDL and DBA maintenance use restricted superuser/migration execution without granting `BYPASSRLS` to runtime traffic. |

---

## 2. Tenant-to-Table Classification & Policy Matrix

### A. Global / Non-Tenant-Private Tables (No Business-Row RLS)

| Table | Rationale |
|---|---|
| `accounts_user`, `accounts_user_groups`, `accounts_user_user_permissions` | Multi-institution users authenticate globally before selecting an institution; credentials/email live once per user. |
| `tenants_institution` | Institution directory metadata referenced during login, institution listing, and foreign keys. |
| `auth_group`, `auth_group_permissions`, `auth_permission`, `django_*` | Django framework auth metadata, migrations table, session store, and admin logs. |

### B. Identity-Bootstrap + Tenant-Scoped Tables (`ENABLE` + `FORCE ROW LEVEL SECURITY`)

| Table | `SELECT` Policy | `INSERT` / `UPDATE` / `DELETE` Policy |
|---|---|---|
| `tenants_institution_membership` | `institution_id = talenttrace_current_tenant_id() OR user_id = talenttrace_current_user_id()` | `USING (institution_id = talenttrace_current_tenant_id()) WITH CHECK (institution_id = talenttrace_current_tenant_id())` |
| `tenants_institution_invitation` | `institution_id = talenttrace_current_tenant_id() OR lower(email) = talenttrace_current_user_email()` | `USING (institution_id = talenttrace_current_tenant_id()) WITH CHECK (institution_id = talenttrace_current_tenant_id())` |

### C. Strict Tenant-Isolated Business Tables (`ENABLE` + `FORCE ROW LEVEL SECURITY`)

All 13 tables enforce strict equality (`institution_id = talenttrace_current_tenant_id()` for `SELECT`, `INSERT`, `UPDATE`, `DELETE` — or join-table parent lookup):

| Table | Isolation Expression | Additional Protection |
|---|---|---|
| `students_profile` | `institution_id = talenttrace_current_tenant_id()` | Academic fields read-only for students in DRF |
| `students_education_record` | `institution_id = talenttrace_current_tenant_id()` | Verification flag protected in DRF |
| `evidence_artifact` | `institution_id = talenttrace_current_tenant_id()` | SHA-256 fingerprint + verified recruiter gate |
| `competencies_taxonomy` | `institution_id = talenttrace_current_tenant_id()` | Unique `(institution_id, skill_name)` |
| `competencies_skill_competency` | `institution_id = talenttrace_current_tenant_id()` | 3-tier `claimed` / `ai_inferred` / `verified` separation |
| `competencies_skill_competency_evidence_artifacts` | `EXISTS (SELECT 1 FROM competencies_skill_competency c WHERE c.id = skillcompetency_id AND c.institution_id = talenttrace_current_tenant_id())` | M2M link isolation via parent competency tenant |
| `competencies_history` | `institution_id = talenttrace_current_tenant_id()` | Immutable provenance log |
| `assessments_practical_assessment` | `institution_id = talenttrace_current_tenant_id()` | TPO-managed prompts |
| `assessments_question` | `institution_id = talenttrace_current_tenant_id()` | Assessment child isolation |
| `assessments_attempt` | `institution_id = talenttrace_current_tenant_id()` | Manual review isolation |
| `placements_drive` | `institution_id = talenttrace_current_tenant_id()` | Recruiter `created_by` ownership in DRF |
| `placements_drive_application` | `institution_id = talenttrace_current_tenant_id()` | Mandatory human officer decision gate |
| `audit_event` | `institution_id = talenttrace_current_tenant_id()` | Plus `trg_audit_event_immutable` (`BEFORE UPDATE OR DELETE`) trigger |
