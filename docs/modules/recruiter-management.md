# Recruiter Collaboration Module

> **Status:**
> - Tenant-level recruiter membership scoping (`IsScopedRecruiterOrInstitutionStaff` and `/api/v1/tenants/institutions/<uuid:institution_id>/directory/`): `IMPLEMENTED_AND_TESTED` (SQLite test DB).
> - Web `apps/web/src/features/recruiter/` and domain workflows (job posting, consented dossier review, interview round tracking): `SCAFFOLDED` / `PLANNED`.

## Scope

- Core tenant RBAC: `services/core-api/tenants/permissions.py` (`IMPLEMENTED_AND_TESTED`)
- Web folder: `apps/web/src/features/recruiter` (`SCAFFOLDED`)
- Core domain models: `placements` + `competencies` (`PLANNED`)

## Planned Capabilities (`PLANNED`)

- Publish structured job descriptions and competency rubrics for campus drives.
- Review consented, verified student competency dossiers rather than unverified self-declared resumes.
- Record interview round outcomes and offer statuses under institutional placement oversight.
