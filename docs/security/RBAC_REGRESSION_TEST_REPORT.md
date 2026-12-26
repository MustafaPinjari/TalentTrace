# RBAC Regression Test Report (Phase 2)

**Test Settings:** SQLite test configuration (`services/core-api/config/settings_test.py`)  
**Total Core API Automated Tests Executed:** `23` (`23 PASSED`, `0 FAILED`)  
**PostgreSQL Live Suite:** `BLOCKED` (awaiting host `talenttrace` DB role provisioning on `127.0.0.1:5433`)

---

## 1. Endpoints & Methods Verified

All domain routers (`accounts`, `tenants`, `students`, `evidence`, `competencies`, `assessments`, `placements`, `audit`) were audited across `GET`, `POST`, `PATCH`, `PUT`, and `DELETE`:
- Views using `HasPermissionCode` (`permission_by_method` / `HasPermissionCode.for_code(...)`) fail closed (`403 Forbidden`) for unauthenticated roles, missing permission codes, cross-tenant IDs, and unmapped HTTP methods (`PUT`/`DELETE`).
- Server-side `resolve_verified_membership()` rejects forged `X-Institution-Id`, conflicting URL vs header selectors, payload `tenant_id` injection, revoked/inactive memberships, and ambiguous multi-institution calls without selectors (`403 Forbidden`).

---

## 2. Role Boundary Regression Matrix (`tenants/test_rbac_security.py`, `accounts/tests.py`, `placements/tests.py`)

| Role | Verified Regression Coverage | Result |
|---|---|---|
| **`student`** | Isolated to own profile, evidence, competencies, attempts, applications; `PATCH /students/me/` ignores `cgpa`/`department`; denied `/students/<peer>/`, `/evidence/<peer>/`, `/competencies/skill-gap/` for peer `student_id`, `/evidence/.../verify/`, `/audit/`, `/memberships/` write, and `PUT`/`DELETE` (`403`). Cannot self-verify `EducationRecord` or add peer education records (`403`). | `PASS` (SQLite) |
| **`tp_officer`** | Isolated strictly to verified active institution (`403` on Institution B routes and cross-tenant object IDs); performs evidence verify/flag/reject (reason required on flag/reject), practical assessment review, JD skill normalization, advisory shortlisting, and mandatory human placement decisions; cannot impersonate students or assign memberships (`403`). | `PASS` (SQLite) |
| **`recruiter`** | Denied `/memberships/` (`403`), non-consented student profiles (`403`), unverified/flagged/rejected evidence (`403`), unverified `ai_inferred`/`claimed`/`gap` competencies, and unapproved applications (`403` / empty queryset). Cannot `PATCH` another recruiter's private drives (`403`); withdrawal of `is_recruiter_visible=False` immediately revokes recruiter visibility across students, evidence, and applications. | `PASS` (SQLite) |
| **`university_admin`** | Manages institutional memberships (`POST`/`PATCH` with automatic `AuditEvent`), inspects full `/rbac/` policy matrix and SHA-256 audit ledger, holds read-only governance oversight; explicitly denied student impersonation, drive creation, operational evidence verification, and placement approvals (`403`). | `PASS` (SQLite) |
