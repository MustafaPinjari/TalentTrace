# Tenant Isolation & Security Test Report

> **Database Test Context:** All Django automated tests in this report were executed against SQLite test settings (`config.settings_test`, in-memory DB). Live PostgreSQL 16/19 integration remains **PENDING** (`psycopg.OperationalError: password authentication failed for user "talenttrace"` on `127.0.0.1:5433`).

---

## 1. Test Execution Summary

Command executed inside `services/core-api`:

```powershell
.venv\Scripts\python.exe manage.py test --settings=config.settings_test -v 2
```

- **Total Tests Executed:** `20`
- **Passed:** `20` (`Ran 20 tests in 35.091s ... OK`)
- **Failed / Skipped:** `0`
- **Django Check (`--settings=config.settings_test`):** `0` issues
- **Migrations Dry-Run (`makemigrations --check --dry-run --settings=config.settings_test`):** `No changes detected`
- **OpenAPI Validation (`spectacular --validate --fail-on-warn --settings=config.settings_test`):** `0` errors, `0` warnings

---

## 2. Verified Isolation & Attack Scenarios (`tenants.test_rbac_security`, `tenants.tests`, `accounts.tests`, `placements.tests`, `audit.tests`)

| Category | Test Scenario | Verified Result | Test Method |
|---|---|---|---|
| **Student Isolation (5A)** | Student A sees only own evidence list; peer `GET /evidence/<peer_id>/` returns `403` | PASS (`403`) | `test_student_isolation_and_protected_academic_fields` |
| **Student Integrity (5A)** | Student `PATCH /students/me/` ignores `cgpa` and `department`; only `github_username`/`portfolio_url`/`bio`/`is_recruiter_visible` update | PASS | `test_student_isolation_and_protected_academic_fields` |
| **Student Isolation (5A)** | Student `POST /competencies/skill-gap/` with peer `student_id` or `GET /students/<peer_id>/` returns `403`; applications list is self-only | PASS (`403`) | `test_student_isolation_and_protected_academic_fields` |
| **Student Privileges (5A)** | Student denied `/audit/` and `/evidence/<id>/verify/` (`403`) | PASS (`403`) | `test_student_isolation_and_protected_academic_fields` |
| **Recruiter Isolation (5C)** | Recruiter denied `/memberships/` (`403`); `/students/` returns only `is_recruiter_visible=True` profiles; hidden peer returns `403` | PASS (`403`) | `test_recruiter_consent_evidence_and_job_ownership_isolation` |
| **Recruiter Evidence Scope (5C)** | Recruiter `/evidence/` returns strictly `VERIFIED` + consented artifacts; unverified submission detail returns `403` | PASS (`403`) | `test_recruiter_consent_evidence_and_job_ownership_isolation` |
| **Recruiter Competency Scope (5C)** | Recruiter `/competencies/` excludes internal `GAP` records | PASS | `test_recruiter_consent_evidence_and_job_ownership_isolation` |
| **Recruiter Job Ownership (5C)** | Recruiter cannot view or `PATCH` another recruiter's private (`is_recruiter_visible=False`) drive (`403`), while editing own drive returns `200` | PASS | `test_recruiter_consent_evidence_and_job_ownership_isolation` |
| **Recruiter Decision Boundary (5C)** | Recruiter cannot execute human placement `/decision/` (`403`) and cannot see unapproved applications | PASS (`403`) | `test_recruiter_consent_evidence_and_job_ownership_isolation`, `test_evidence_to_human_approved_placement_and_recruiter_scope` |
| **TPO Cross-Tenant Isolation (5B)** | TPO Alpha denied Institution Beta `/students/` and Beta object `/evidence/<beta_id>/` (`403`) | PASS (`403`) | `test_tpo_and_university_admin_separation_of_duties_and_cross_tenant` |
| **TPO Role Boundaries (5B)** | TPO cannot `PATCH /students/me/` or `POST /memberships/` (`403`) | PASS (`403`) | `test_tpo_and_university_admin_separation_of_duties_and_cross_tenant` |
| **Admin Separation of Duties (5D)** | University Admin cannot submit student evidence, create recruiter/campus drives, verify evidence, or approve/reject placement decisions (`403`) | PASS (`403`) | `test_tpo_and_university_admin_separation_of_duties_and_cross_tenant` |
| **Admin Cross-Tenant & Audit Immutability (5D)** | Cross-tenant membership read/patch rejected (`403`); ORM `.save()` on existing `AuditEvent` raises `ValidationError`; retrospective DB tamper breaks `verify_chain()` | PASS | `test_university_admin_can_assign_and_manage_within_own_tenant_only`, `test_audit_hash_chain_detects_tampering` |
| **Tenant Header/Selector Forgery (5E)** | Spoofed `X-Institution-Id`, conflicting URL vs header selectors, payload `tenant_id` injection, deactivated/revoked memberships, and ambiguous multi-tenant requests all rejected (`403`) | PASS (`403`) | `test_client_supplied_tenant_selector_is_never_trusted_without_membership`, `test_deactivated_membership_and_conflicting_headers_are_denied` |
| **Multi-Institution Role Switching (9)** | Single user holding `student` in Alpha and `tp_officer` in Beta receives strictly role-matched `/accounts/me/` permission sets, `/dashboard/` counts, and `/rbac/` flags per verified institution | PASS | `test_multi_institution_role_switching_dashboards_and_rbac_endpoint` |

---

## 3. Remaining Database Verification Gap

- PostgreSQL Row-Level Security (RLS) is **not** implemented; multi-tenant isolation relies on Django application scoping (`resolve_verified_membership`, `scope_queryset_for_membership`, and `HasPermissionCode`).
- Full PostgreSQL migration and runtime execution must be re-run after creating and authenticating the `talenttrace` role on the host PostgreSQL instance.
