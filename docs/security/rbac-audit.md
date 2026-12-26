# TalentTrace RBAC & Authorization Audit

> **Audit Scope:** `services/core-api` (`accounts`, `tenants`, `students`, `evidence`, `competencies`, `assessments`, `placements`, `audit`), `apps/web`, and `apps/mobile`.  
> **Authoritative Roles:** Preserved `tenants.models.MembershipRole` values (`student`, `tp_officer`, `recruiter`, `university_admin`).

---

## 1. Executive Summary

Prior to this audit, authorization in `services/core-api` was split between 7 coarse DRF permission classes (`tenants/permissions.py`) and ad-hoc inline `if membership.role != ...` branches inside domain views. Meanwhile, `apps/web` exposed a single `/` tabbed workspace (`WorkspaceApp.tsx`) relying on client-side tab toggles rather than role-specific App Router routes and sidebars, and repository documentation lagged behind the implemented domain modules.

This audit resolved six concrete security and authorization defects without altering `MembershipRole` values or deleting existing migrations:

1. **Self-Escalation of Academic CGPA & Department (`students/serializers.py`) — CRITICAL:** `StudentProfileUpdateSerializer` previously permitted students to `PATCH` `cgpa`, `department`, and `graduation_year` via `/students/me/`, bypassing institutional academic integrity controls and influencing placement advisory scoring. **Fixed:** Restricted self-service updates strictly to `github_username`, `portfolio_url`, `bio`, and `is_recruiter_visible`.
2. **Unverified & Flagged Evidence Exposure to Recruiters (`evidence/views.py`) — HIGH:** `EvidenceListCreateView` previously scoped recruiters by `{"student__is_recruiter_visible": True}` without filtering out unverified or flagged artifacts. **Fixed:** Recruiter reads are now restricted to `verification_status="verified"` AND `student__is_recruiter_visible=True`, backed by an explicit object-level `EvidenceDetailView` check.
3. **Lack of Recruiter Job Ownership Checks (`placements/views.py`) — HIGH:** `PlacementDriveListCreateView` exposed internal drives (`is_recruiter_visible=False`) to all recruiters, and no detail endpoint enforced `created_by` ownership. **Fixed:** Recruiter drive reads filter by `Q(is_recruiter_visible=True) | Q(created_by=request.user)` and `PlacementDriveDetailView` rejects recruiter `PATCH` updates unless `drive.created_by_id == request.user.id`.
4. **University Admin vs. T&P Officer Separation of Duties (`tenants/permission_codes.py`) — MEDIUM:** Coarse `IsTPOfficerOrUniversityAdmin` previously granted `university_admin` direct operational verification (`evidence/verify/`), assessment grading, and placement candidate approval alongside drive creation. **Fixed:** Operational verification and human placement eligibility decisions are scoped to `tp_officer` (`evidence.review`, `assessment.attempt.review`, `placement.application.shortlist`, `placement.application.review`), while `university_admin` retains read-only governance oversight, `audit.view`, and `institution.membership.manage`.
5. **Recruiter Leakage on `/memberships/` & Skill-Gap Role Assumption (`tenants/views.py`, `competencies/views.py`) — MEDIUM:** `/memberships/` previously permitted `GET` with `recruiter_filter` (forcing recruiters off `/directory/`), and `SkillGapAnalysisView` returned misleading `404` responses when non-students invoked it or omitted `student_id`. **Fixed:** `/memberships/` now requires `institution.membership.view` (excluding `recruiter`), and `SkillGapAnalysisView` enforces `competency.skill_gap`, prevents students from querying peers via `student_id` (`403`), and validates tenant ownership for TPO queries.
6. **Silent Membership Mutations & Mutable Audit ORM Saves (`tenants/views.py`, `audit/models.py`) — MEDIUM:** Membership creation/updates in `tenants/views.py` did not record `AuditEvent` entries, and `AuditEvent.save()` did not block ORM updates on existing rows. **Fixed:** Added `AuditEvent.record` calls on membership create/update and enforced an append-only check in `AuditEvent.save()`.

---

## 2. Centralized Authorization Architecture (`tenants/permission_codes.py` & `HasPermissionCode`)

Authorization is now defined in one server-side policy registry (`services/core-api/tenants/permission_codes.py`) and enforced by `tenants.permissions.HasPermissionCode`:

- **Verified Membership Resolution:** Every tenant-scoped request resolves `resolve_verified_membership(request, view)` against active rows (`InstitutionMembership.objects.active()`), cross-checking URL kwargs and `HTTP_X_INSTITUTION_ID` headers and rejecting mismatches or unauthenticated contexts with `403 Forbidden`.
- **Policy Enforcement:** Views declare `permission_by_method` or `HasPermissionCode.for_code("<permission.code>")`.
- **Object-Level Guarantees:** `HasPermissionCode.has_object_permission` enforces `_matches_tenant(obj, membership)` across every resource and binds `student` reads/writes strictly to `get_object_owner_id(obj) == request.user.id`.
- **Consent Filtering:** Recruiter list and detail endpoints (`students`, `evidence`, `competencies`, `assessments/attempts`, `placements/applications`, `directory`) enforce `is_recruiter_visible=True` plus verification/approval gates at the database queryset and object level.

---

## 3. Authentication & Legacy Field Check

- `accounts.User` preserves a legacy `role` field (`student`, `placement_officer`, `recruiter`, `institution_admin`) from initial migration `0001_initial.py`. Inspection confirms `UserProfileSerializer`, `resolve_verified_membership`, `HasPermissionCode`, and all domain views ignore `User.role` and derive authority exclusively from `tenants.InstitutionMembership.role`.
- Session cookie authentication (`SessionAuthentication`) remains the active baseline (`accounts/views.py`). JWT tokens, MFA, OIDC/SAML SSO, and DRF request throttling remain `PLANNED` (see [Security Overview](security-overview.md)).
