# Role-Permission Matrix

> **Source of Truth:** `services/core-api/tenants/permission_codes.py`, `services/core-api/tenants/permissions.py`, and DRF view configurations across `services/core-api`.  
> **Scope Rule:** All permissions below apply strictly inside the user's **verified active institution** (`InstitutionMembership`). Cross-tenant access is uniformly **Denied**.

---

## 1. Centralized Permission Code Assignments

| Permission Code | Student | T&P Officer | Recruiter | University Admin | Implementation Status |
|---|---|---|---|---|---|
| `dashboard.view` | Allowed (self metrics) | Allowed (tenant metrics) | Allowed (consented metrics) | Allowed (governance metrics) | `IMPLEMENTED_AND_TESTED` |
| `student.profile.view` | Own only | All in tenant | Consented (`is_recruiter_visible=True`) | All in tenant (read-only) | `IMPLEMENTED_AND_TESTED` |
| `student.profile.view_all` | Denied | Allowed | Denied | Allowed | `IMPLEMENTED_AND_TESTED` |
| `student.profile.update` | Own non-academic + consent only | Denied | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `evidence.submit` | Own student profile only | Denied | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `evidence.view` | Own only | All in tenant | Verified + Consented only | All in tenant (read-only) | `IMPLEMENTED_AND_TESTED` |
| `evidence.analyze` | Own only | Tenant artifacts | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `evidence.review` | Denied | Verify / Flag (tenant) | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `competency.view` | Own only | All in tenant | Consented non-GAP skills | All in tenant (read-only) | `IMPLEMENTED_AND_TESTED` |
| `competency.claim` | Own student profile only | Denied | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `competency.review` | Denied | Via evidence/assessment review | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `competency.skill_gap` | Own profile only | Specified tenant `student_id` | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `assessment.view` | Active prompts + own attempts | Active prompts + all attempts | Active prompts + passed/consented | Active prompts + all attempts | `IMPLEMENTED_AND_TESTED` |
| `assessment.manage` | Denied | Create assessments | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `assessment.attempt.submit` | Own student profile only | Denied | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `assessment.attempt.review` | Denied | Score & review attempts | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `placement.drive.view` | All institution drives | All institution drives | `is_recruiter_visible` or own drives | All institution drives | `IMPLEMENTED_AND_TESTED` |
| `placement.drive.manage` | Denied | Create & update drives | Denied (uses `recruiter.job.manage`) | Denied | `IMPLEMENTED_AND_TESTED` |
| `placement.application.apply` | Open drives (self) | Denied | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `placement.application.view` | Own applications | All tenant applications | Consented + `human_decision=approved` | All tenant applications (read-only) | `IMPLEMENTED_AND_TESTED` |
| `placement.application.shortlist` | Denied | Advisory scoring trigger | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `placement.application.review` | Denied | Approve / Reject eligibility | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| `recruiter.job.manage` | Denied | Denied | Create & update own (`created_by`) drives | Denied | `IMPLEMENTED_AND_TESTED` |
| `recruiter.candidate.view` | Denied | Via directory/students | Consented (`is_recruiter_visible=True`) | Via directory/students | `IMPLEMENTED_AND_TESTED` |
| `institution.membership.view` | Own membership only | All tenant memberships | Denied (`403` on `/memberships/`, uses `/directory/`) | All tenant memberships | `IMPLEMENTED_AND_TESTED` |
| `institution.membership.manage` | Denied | Denied | Denied | Assign & update tenant memberships | `IMPLEMENTED_AND_TESTED` |
| `institution.settings.view` | Denied | Denied | Denied | Full RBAC & institution profile | `IMPLEMENTED_AND_TESTED` |
| `audit.view` | Denied | Tenant hash-chained ledger | Denied | Tenant hash-chained ledger | `IMPLEMENTED_AND_TESTED` |

---

## 2. Resource Operation Audit Matrix (23 Platform Resources)

| # | Resource | Student | T&P Officer | Recruiter | University Admin | Status |
|---|---|---|---|---|---|---|
| 1 | **Accounts (`/accounts/me/`)** | Read / Update self (`full_name`, `phone`, `headline`) | Read / Update self | Read / Update self | Read / Update self | `IMPLEMENTED_AND_TESTED` |
| 2 | **Student profiles** | Read own; Update portfolio + consent (CGPA read-only) | Read all in tenant | Read consented (`is_recruiter_visible=True`) | Read all in tenant | `IMPLEMENTED_AND_TESTED` |
| 3 | **Education records** | Planned | Planned | Planned | Planned | `PLANNED` |
| 4 | **Projects (via `EvidenceArtifact`)** | Create / Read / Analyze own | Read / Analyze / Verify / Flag | Read Verified + Consented | Read all in tenant | `IMPLEMENTED_AND_TESTED` |
| 5 | **Certifications (via `EvidenceArtifact`)** | Create / Read / Analyze own | Read / Analyze / Verify / Flag | Read Verified + Consented | Read all in tenant | `IMPLEMENTED_AND_TESTED` |
| 6 | **Evidence artifacts** | Create / Read / Analyze own | Read / Analyze / Verify / Flag | Read Verified + Consented only | Read all in tenant | `IMPLEMENTED_AND_TESTED` |
| 7 | **Evidence reviews** | Read own review status | Create review decision (`verified`/`flagged`) | Read only on Verified+Consented | Read audit history only | `IMPLEMENTED_AND_TESTED` |
| 8 | **Competency claims** | Create / Read own | Read all / Updated via review | Read Consented non-GAP skills | Read all in tenant | `IMPLEMENTED_AND_TESTED` |
| 9 | **Verification decisions** | Read own | Approve verification via review | Read only (verified+consented) | Read-only oversight | `IMPLEMENTED_AND_TESTED` |
| 10 | **Learning paths (`skill-gap`)** | Read/compute advisory path (self) | Compute advisory path for tenant student | Denied | Denied | `IMPLEMENTED_AND_TESTED` |
| 11 | **Job descriptions / Drives** | Read institution drives | Create / Read / Update campus drives | Create / Read public or own; Update own only | Read-only oversight | `IMPLEMENTED_AND_TESTED` |
| 12 | **Placement drives** | Read / Apply to `open` | Create / Update / Shortlist / Decide | Create / Update own drives | Read-only oversight | `IMPLEMENTED_AND_TESTED` |
| 13 | **Applications** | Create (apply) / Read own | Read all / Advisory shortlist / Approve or Reject | Read Approved + Consented on visible/own drives | Read-only oversight | `IMPLEMENTED_AND_TESTED` |
| 14 | **Interviews** | Not implemented | Not implemented | Not implemented | Not implemented | `DOCUMENTED_NOT_IMPLEMENTED` |
| 15 | **Interview feedback** | Not implemented | Not implemented | Not implemented | Not implemented | `DOCUMENTED_NOT_IMPLEMENTED` |
| 16 | **Placement offers** | Not implemented | Not implemented | Not implemented | Not implemented | `PLANNED` |
| 17 | **Recruiter profiles** | N/A | Read in memberships | Membership summary (`self`) | Manage recruiter membership | `IMPLEMENTED_AND_TESTED` |
| 18 | **Company records** | N/A (text on drive) | Text field on `PlacementDrive` | Text field on `PlacementDrive` | N/A | `PLANNED` |
| 19 | **Institutional memberships** | Read own only | Read tenant list & detail | Read `/directory/` (consented only); `403` on `/memberships/` | Create / Read / Update within tenant | `IMPLEMENTED_AND_TESTED` |
| 20 | **Institutional configuration (`rbac`, `institution`)** | Read basic active institution | Read basic active institution | Read basic active institution | Read institution profile + full `/rbac/` matrix | `IMPLEMENTED_AND_TESTED` |
| 21 | **Audit logs (`AuditEvent`)** | Denied | Read tenant ledger + chain check | Denied | Read tenant ledger + chain check (immutable) | `IMPLEMENTED_AND_TESTED` |
| 22 | **AI recommendations** | Advisory scan on own evidence / skill-gap | Advisory shortlist & evidence scan | Read advisory score only on Approved+Consented | Read-only governance inspection | `IMPLEMENTED_AND_TESTED` (deterministic rules) |
| 23 | **Assessment records** | Read active challenges / Submit attempt / Read own | Create challenge / Read all / Review & score attempts | Read challenges & Passed+Consented attempts | Read-only oversight | `IMPLEMENTED_AND_TESTED` |
