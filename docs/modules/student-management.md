# Student Management Module

> **Status:** `SCAFFOLDED` — `services/core-api/students/` contains empty Django app boilerplate (`models.py`, `views.py`, `tests.py`), and `apps/web/src/features/student/` / `apps/mobile/lib/features/profile/` contain `.gitkeep` placeholders only. All student profile CRUD and academic import workflows are `PLANNED`.

## Scope

- Django app: `services/core-api/students` (`SCAFFOLDED`)
- Web feature folder: `apps/web/src/features/student` (`SCAFFOLDED`)
- Mobile feature folder: `apps/mobile/lib/features/profile` (`SCAFFOLDED`)

## Planned Capabilities (`PLANNED`)

- Tenant-scoped `StudentProfile` inheriting `tenants.models.TenantScopedModel` (enrollment ID, branch, graduation cohort, verified academic standing).
- Explicit student consent settings for sharing verified competency dossiers with recruiters.
- Portfolio summary aggregating verified evidence, assessments, and readiness indicators.
