# Role-Based Access Control (RBAC)

> **Status Summary:** Institution-specific `MembershipRole` (`student`, `tp_officer`, `recruiter`, `university_admin`), server-side membership resolution, centralized permission codes (`tenants/permission_codes.py`), `HasPermissionCode`, and tenant/consent object-level scoping are `IMPLEMENTED_AND_TESTED` across `accounts`, `tenants`, `students`, `evidence`, `competencies`, `assessments`, `placements`, and `audit` (`20` tests passing on SQLite test settings; live PostgreSQL 16 integration remains `IMPLEMENTED_NOT_FULLY_VERIFIED`). See [Role-Permission Matrix](role-permission-matrix.md) and [RBAC Audit](rbac-audit.md).

## Authoritative Roles (`tenants.models.MembershipRole`)

- **`student`**: Accesses and updates only their own records within their verified institution (portfolio links, bio, and `is_recruiter_visible` consent; academic CGPA and department are read-only).
- **`tp_officer`** (T&P Officer): Institutional operational authority for student directory visibility, evidence review/verification, assessment creation & grading, skill-gap evaluation, campus drive management, advisory shortlisting, and mandatory human placement eligibility approvals.
- **`recruiter`**: Consent-scoped read access (`is_recruiter_visible=True` + verified evidence + TPO-approved applications), plus creation and self-owned (`created_by`) editing of job drives. Denied `/memberships/`, non-consented dossiers, peer recruiter private drives, and operational verification/approval gates.
- **`university_admin`**: Institutional governance, user/membership assignment (`institution.membership.manage`), centralized RBAC policy inspection (`institution.settings.view`), hash-chained audit ledger (`audit.view`), and read-only institutional oversight. Separated from student impersonation and operational TPO/recruiter decisions.

*(Note: `accounts.User.role` remains on the user model from initial migration `0001_initial.py`; authoritative tenant authorization uses `tenants.InstitutionMembership.role` and `tenants.permission_codes.ROLE_PERMISSIONS`.)*

## Implemented DRF Permission Architecture (`tenants/permissions.py`) — `IMPLEMENTED_AND_TESTED`

| Permission Class | Purpose |
|---|---|
| `HasPermissionCode` | Enforces centralized role-to-permission codes from `tenants/permission_codes.py` (`dashboard.view`, `evidence.review`, `placement.application.review`, `recruiter.job.manage`, `institution.membership.manage`, `audit.view`, etc.) alongside tenant match and student self-ownership. |
| `IsActiveTenantMember` | Requires active authenticated user + verified active `InstitutionMembership` + matching object `institution_id`. |
| `HasInstitutionRole` | Enforces `allowed_institution_roles` within the verified institution and denies cross-tenant objects. |
| `IsUniversityAdmin` | Restricts access to `university_admin` members of the verified institution. |
| `IsTPOfficerOrUniversityAdmin` | Legacy shared staff permission class retained for institutional staff helpers; operational endpoints use `HasPermissionCode` for least privilege. |
| `IsStudentSelfOrInstitutionStaff` | Students access only objects where `get_object_owner_id(obj) == request.user.id`; `tp_officer` and `university_admin` access tenant objects. |
| `IsScopedRecruiterOrInstitutionStaff` | Grants `recruiter` safe-method access only to explicitly `is_recruiter_visible=True` (or self) tenant objects; grants `tp_officer` and `university_admin` institutional visibility. |
| `DenyCrossTenantAccess` | Object-level guard rejecting any resource whose `institution_id` mismatches the verified membership. |

See [Role-Permission Matrix](role-permission-matrix.md) for the complete 28-code and 23-resource authorization tables.
