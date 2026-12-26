# Role-Based Dashboard Architecture

This document defines the multi-role dashboard architecture implemented in `apps/web` (`Next.js 16` App Router) and backed by `services/core-api`.

---

## 1. Routing & Server-Verified Context Resolution

```mermaid
flowchart TD
    Auth["/ Login & Session Check (/api/v1/accounts/me/)"] --> Redirect["/dashboard Context Resolver"]
    Redirect -->|role = student| Student["/dashboard/student"]
    Redirect -->|role = tp_officer| TPO["/dashboard/tpo"]
    Redirect -->|role = recruiter| Recruiter["/dashboard/recruiter"]
    Redirect -->|role = university_admin| Admin["/dashboard/admin"]

    Student & TPO & Recruiter & Admin --> Guard["DashboardShell Role Parity Check"]
    Guard -->|Mismatch| Deny["403 Workspace Role Mismatch + Redirect"]
    Guard -->|Match| Data["GET /api/v1/tenants/institutions/<id>/dashboard/"]
```

### Key Architectural Controls

1. **Dedicated Role Routes (`apps/web/src/app/dashboard/*`):**
   - `/dashboard`: Reads server-returned `user.memberships` from `GET /api/v1/accounts/me/` and routes to the active institution's role path (`/dashboard/student`, `/dashboard/tpo`, `/dashboard/recruiter`, `/dashboard/admin`).
   - **No Client-Side Role Escalation:** `DashboardShell.tsx` compares the current route's `ROUTE_TO_ROLE` against the server-returned active `InstitutionMembership.role`. Direct navigation by a student to `/dashboard/admin` displays a `403 Workspace Role Mismatch` screen, while every backend API call independently enforces `HasPermissionCode` and `resolve_verified_membership()`.
2. **Multi-Institution Context Switcher:**
   - Users belonging to multiple institutions (e.g., `student` at Institution A and `tp_officer` at Institution B) select an institution in `DashboardShell`, which stores the selected ID for UI navigation (`?institution=<uuid>`), resets active view state, and routes cleanly to the role workspace corresponding to that institution's verified membership.
3. **Real-Data Summary Endpoint (`GET /api/v1/tenants/institutions/<uuid>/dashboard/`):**
   - Implemented in `services/core-api/tenants/dashboard.py` (`build_role_dashboard_payload`) and exposed via `InstitutionDashboardView`.
   - Returns **only** database metrics permitted for the caller's verified role and consent scope (e.g., recruiters receive `consented_candidates` and `verified_consented_evidence`, never private institutional totals) along with live `module_statuses` metadata.
4. **Honest Unimplemented Module Representation:**
   - Planned or documented-only capabilities (notifications, security/MFA settings, interview scheduling, offer management, branches/departments, subscription billing) render `UnimplementedCapabilityNotice` describing exact engineering prerequisites instead of hardcoded placeholder counts.

---

## 2. Dashboard Inventory & Classification

| Role Route | Navigation Section | Status | Backend Source / Notes |
|---|---|---|---|
| `/dashboard/student` | Overview, My Profile & Consent, Evidence Vault, Competencies, Skill Gap & Learning, Assessments, Opportunities & Tracker | `IMPLEMENTED_AND_TESTED` (API) / Build Verified (UI) | Real endpoints under `/students/me/`, `/evidence/`, `/competencies/`, `/assessments/`, `/placements/`, `/dashboard/` |
| `/dashboard/student` | Notifications, Security Settings | `PLANNED` | Displayed via honest status panel (no fake alerts/settings) |
| `/dashboard/tpo` | Overview, Student Directory & Dossiers, Evidence Review, Skill Gap Analytics, Assessment Reviews, Placement Drives, Eligibility & Decisions | `IMPLEMENTED_AND_TESTED` (API) / Build Verified (UI) | Real endpoints under `/students/`, `/evidence/<id>/verify/`, `/competencies/skill-gap/`, `/assessments/attempts/<id>/review/`, `/placements/` |
| `/dashboard/tpo` | Interviews & Outcomes, Reports & Notifications | `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED` | Displayed via honest status panel |
| `/dashboard/recruiter` | Overview, Job Management (own edits), Candidate Discovery (`is_recruiter_visible=True`), Approved Shortlist | `IMPLEMENTED_AND_TESTED` (API) / Build Verified (UI) | Consent & approval filtering verified in `tenants.test_rbac_security` |
| `/dashboard/recruiter` | Interview Pipeline, Offers & Analytics | `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED` | Displayed via honest status panel |
| `/dashboard/admin` | Overview, Institution Profile, User & Memberships, RBAC Policy Matrix, Placement Governance (read-only), Audit Centre | `IMPLEMENTED_AND_TESTED` (API) / Build Verified (UI) | Real endpoints `/institutions/<id>/`, `/memberships/`, `/rbac/`, `/placements/` (read-only), `/audit/` |
| `/dashboard/admin` | Compliance & Plans (Departments, AI Governance editor, Subscription) | `PLANNED` / `SCAFFOLDED` | Displayed via honest status panel |
| Mobile (`apps/mobile`) | Initial Overview Screen (`InitialOverviewScreen`) | `SCAFFOLDED` | Flutter + Riverpod + GoRouter + Dio skeleton only; role auth & dashboards pending |
