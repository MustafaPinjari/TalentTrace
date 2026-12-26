# TalentTrace — Complete RBAC, Dashboard & Functionality Audit Report

**Audit Target:** `TalentTrace` (`services/core-api`, `services/agent-api`, `apps/web`, `apps/mobile`, `docs/`)  
**Authoritative Roles Audited:** `student`, `tp_officer`, `recruiter`, `university_admin`  
**Verification Environment:** Django SQLite test database (`config.settings_test`), FastAPI `unittest`, Next.js `eslint` + `next build`, Flutter analyzer & widget test. Live PostgreSQL integration on port `5433` remains **PENDING** (`talenttrace` DB role auth failure).

---

## 1. Existing Implementation Baseline (Pre-Audit Inspection)

Inspection of the actual repository prior to edits confirmed:
- `services/core-api` contained implemented models, migrations, serializers, views, and URLs across `accounts`, `tenants`, `students`, `evidence`, `competencies`, `assessments`, `placements`, and `audit` (with SHA-256 hash-chained `AuditEvent`).
- `tenants` enforced server-side membership resolution (`resolve_verified_membership`) and 7 coarse DRF permission classes (`permissions.py`).
- `apps/web` had `LoginScreen.tsx` and a single `/` client-tabbed `WorkspaceApp.tsx`.
- `apps/mobile` used Flutter (`flutter_riverpod`, `go_router`, `dio`) with only a static `InitialOverviewScreen`.
- Documentation under `docs/` (`IMPLEMENTATION_STATUS.md`, `docs/security/`, `docs/api/README.md`) was stale relative to the domain apps and hash-chained `AuditEvent` present in the working tree.

---

## 2. Security Vulnerabilities & Incorrect Permissions Discovered (And Fixed)

1. **CRITICAL — Student Self-Modification of Verified Academic Fields (`students/serializers.py`):**  
   `StudentProfileUpdateSerializer` exposed `cgpa`, `department`, and `graduation_year` on `PATCH /students/me/`, allowing students to inflate CGPA used in advisory placement eligibility. **Fixed:** Removed academic fields from `StudentProfileUpdateSerializer`; students can update only `github_username`, `portfolio_url`, `bio`, and `is_recruiter_visible`.
2. **HIGH — Unverified/Flagged Evidence Leakage to Recruiters (`evidence/views.py`):**  
   `EvidenceListCreateView` filtered recruiters only by `student__is_recruiter_visible=True`, exposing unverified and flagged submissions, and lacked a dedicated detail guard. **Fixed:** Restricted recruiter evidence queries to `verification_status="verified"` AND `student__is_recruiter_visible=True`, and added `EvidenceDetailView` with object-level ownership and consent validation.
3. **HIGH — Missing Recruiter Job Ownership & Internal Drive Isolation (`placements/views.py`):**  
   All recruiters could see drives with `is_recruiter_visible=False` and lacked object-ownership enforcement on updates. **Fixed:** Scoped recruiter `GET /placements/drives/` via `Q(is_recruiter_visible=True) | Q(created_by=request.user)` and added `PlacementDriveDetailView` restricting recruiter `PATCH` strictly to `created_by == request.user`.
4. **MEDIUM — Coarse `IsTPOfficerOrUniversityAdmin` Conflated Governance with Operational Approvals:**  
   `university_admin` previously held direct operational permissions to verify evidence, score assessment attempts, create placement drives, and approve placement candidates. **Fixed:** Introduced `tenants/permission_codes.py` (`28` permission codes) and `HasPermissionCode`, separating operational verification/approval (`tp_officer`) from governance/RBAC/audit oversight (`university_admin`).
5. **MEDIUM — Recruiter Leakage on `/memberships/` & Skill-Gap Role Bug (`tenants/views.py`, `competencies/views.py`):**  
   `/memberships/` permitted recruiter `GET` queries instead of enforcing `403`, and `SkillGapAnalysisView` failed with `404` when non-students invoked it. **Fixed:** Locked `/memberships/` to `institution.membership.view` (excluding `recruiter`), and updated `SkillGapAnalysisView` to block peer `student_id` access (`403`) while allowing T&P Officers to evaluate specified students inside the same institution.
6. **MEDIUM — Silent Membership Changes & Mutable Audit ORM `.save()` (`tenants/views.py`, `audit/models.py`):**  
   Membership assignments/updates did not log `AuditEvent` records, and `AuditEvent.save()` permitted accidental updates. **Fixed:** Added `AuditEvent.record` calls on membership create/update and guarded `AuditEvent.save()` against updates to persisted records.

---

## 3. Dashboard, API, Frontend & Mobile Gaps Identified

- **Dashboard Inconsistencies (Fixed in Web):** Replaced the single `/` workspace (`WorkspaceApp.tsx`) with dedicated role-specific App Router routes (`/dashboard/student`, `/dashboard/tpo`, `/dashboard/recruiter`, `/dashboard/admin`), role-matched sidebars filtered by server-returned permission codes, a `403 Workspace Role Mismatch` guard in `DashboardShell.tsx`, and an institution switcher that routes cleanly to the active role for the selected institution.
- **Dashboard Summary & RBAC APIs (Added):** Added `GET /api/v1/tenants/institutions/<id>/dashboard/` (role-scoped real database metrics + `module_statuses`) and `GET /api/v1/tenants/institutions/<id>/rbac/` (caller permissions + full policy matrix for `university_admin`), plus `permissions` list inside `GET /api/v1/accounts/me/`.
- **Remaining Unimplemented API/Product Capabilities (Honest Status Rendered):**
  - Education transcript records, notification feeds, company profile entities, interview scheduling & feedback, offer letters, departments/branches hierarchy, billing/subscriptions, and live LLM inference are **not** implemented (`DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED`). Role sidebars mark these transparently via `UnimplementedCapabilityNotice` without fake numbers.
- **Mobile (`apps/mobile`) Gaps:** Remains `SCAFFOLDED` (Flutter + Riverpod + GoRouter + Dio shell with `InitialOverviewScreen` only; login, `/accounts/me/` role resolution, and role dashboards are not yet implemented).

---

## 4. Recommended & Implemented Architecture

1. **Centralized Permission Codes (`services/core-api/tenants/permission_codes.py`):** Preserves the four authoritative `MembershipRole` strings while providing single-source policy governance, OpenAPI transparency, and `/rbac/` introspection.
2. **Defense-in-Depth Layers:** Every request enforces (a) `SessionAuthentication`, (b) `resolve_verified_membership()` (rejecting forged URL/header/payload tenant selectors), (c) `HasPermissionCode` role authorization, (d) `scope_queryset_for_membership` & consent filtering, and (e) UI route-parity checks in `DashboardShell.tsx`.

---

## 5. Summary of Controlled Implementation Changes

- **Backend (`services/core-api`):**
  - Added `tenants/permission_codes.py` and `tenants/dashboard.py`.
  - Updated `tenants/permissions.py` (`HasPermissionCode`), `tenants/scoping.py` (`get_object_owner_id` support for `created_by`), `accounts/serializers.py` (`permissions` on memberships), `tenants/views.py` (`InstitutionDashboardView`, `InstitutionRbacMatrixView`, `AuditEvent` logging on memberships), `tenants/urls.py`.
  - Hardened `students/serializers.py`, `students/views.py`, `evidence/views.py` (`EvidenceDetailView` + verified recruiter filter), `evidence/urls.py`, `competencies/serializers.py`, `competencies/views.py`, `assessments/views.py`, `placements/serializers.py`, `placements/views.py` (`PlacementDriveDetailView` + ownership), `placements/urls.py`, `audit/models.py`, `audit/views.py`.
  - Added `tenants/test_rbac_security.py`.
- **Frontend (`apps/web`):**
  - Added `src/config/navigation.ts`, `src/components/shared/DashboardWidgets.tsx`, `src/components/layout/DashboardShell.tsx`.
  - Added `src/features/student/StudentDashboard.tsx`, `src/features/placement/TpoDashboard.tsx`, `src/features/recruiter/RecruiterDashboard.tsx`, `src/features/administration/AdminDashboard.tsx`.
  - Added App Router pages `src/app/dashboard/page.tsx`, `dashboard/student/page.tsx`, `dashboard/tpo/page.tsx`, `dashboard/recruiter/page.tsx`, `dashboard/admin/page.tsx`, and updated `src/app/page.tsx`, `src/services/talenttrace.ts`, `src/types/domain.ts`.
- **Documentation (`docs/`):**
  - Created/updated `docs/security/rbac-audit.md`, `docs/security/role-permission-matrix.md`, `docs/security/tenant-isolation-test-report.md`, `docs/architecture/dashboard-architecture.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/security/RBAC_DASHBOARD_AUDIT_REPORT.md`, `docs/security/role-based-access-control.md`, `docs/security/security-overview.md`, and `docs/api/README.md`.

---

## 6. Automated Verification Results (Latest Runs)

| Target | Command | Result |
|---|---|---|
| Core API System Check | `python manage.py check --settings=config.settings_test` | PASS (`0 issues`) |
| Core API Migrations Check | `python manage.py makemigrations --check --dry-run --settings=config.settings_test` | PASS (`No changes detected`) |
| Core API OpenAPI Schema | `python manage.py spectacular --validate --fail-on-warn --settings=config.settings_test` | PASS (`0 errors, 0 warnings`) |
| Core API Test Suite (SQLite) | `python manage.py test --settings=config.settings_test -v 2` | PASS (`20 tests in 35.091s, OK`) |
| Agent API Tests | `python -m unittest discover -s tests -v` | PASS (`5 tests in 0.077s, OK`) |
| Web Lint & Production Build | `npm.cmd run lint` & `npm.cmd run build` | PASS (`0` lint errors; built 6 routes) |
| Mobile Analyzer & Tests | `flutter analyze` & `flutter test` | PASS (`No issues found!`, `1` test passed) |
| PostgreSQL Live Connection | `python manage.py showmigrations --plan` (port `5433`) | FAIL / PENDING (`password authentication failed for user "talenttrace"`) |

---

## 7. Remaining Technical Risks

1. **PostgreSQL Runtime Gap:** Direct integration against PostgreSQL 16/19 and Row-Level Security (RLS) remain unverified until the local `talenttrace` role is provisioned.
2. **Production Auth & Edge Controls:** Session auth lacks JWT/OIDC, MFA, DRF rate limiting/throttling, and TLS/HSTS production deployment enforcement.
3. **Browser E2E & Mobile Auth Parity:** UI role guards are verified by TypeScript compilation and backend API tests rather than automated Playwright browser flows, and Flutter mobile (`apps/mobile`) lacks authenticated role screens.
4. **Raw SQL Tampering vs. ORM Immutability:** `AuditEvent.save()` guards against accidental ORM updates; direct SQL `UPDATE`/`DELETE` is detected via `AuditEvent.verify_chain()` rather than blocked by database triggers/permissions until PostgreSQL hardening.
