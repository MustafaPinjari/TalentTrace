# TalentTrace Implementation Status Matrix

This document is the authoritative inventory of what genuinely exists in the TalentTrace repository versus what is scaffolded, documented, or planned. Statuses strictly follow the five-tier classification below.

## Status Definitions

| Status | Meaning |
|---|---|
| `IMPLEMENTED_AND_TESTED` | Functionality exists in source code and passes relevant automated tests. |
| `IMPLEMENTED_NOT_FULLY_VERIFIED` | Code or configuration exists, but target-environment integration or verification remains incomplete. |
| `SCAFFOLDED` | Directories, boilerplate, interfaces, or graph topology exist without full production business logic. |
| `DOCUMENTED_NOT_IMPLEMENTED` | Architecture, specifications, or contracts exist in documentation/schemas without executable implementation. |
| `PLANNED` | Future functionality without meaningful implementation. |

---

## Master Feature & Module Status

| Feature | Status | Source Code | Tests | Known Gaps |
|---|---|---|---|---|
| **Custom Email-First User Model & Profile** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/models.py`, `admin.py`, `migrations/0001`-`0002` | `accounts.tests` (`7` tests PASS on PostgreSQL 16 & SQLite) | Institutional SSO (OIDC/SAML) and MFA remain `PLANNED`. |
| **Session Auth, CSRF, Cookies, Throttling & Auth Audit** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/views.py`, `config/settings.py` | Cookie flags (`HttpOnly`, `SameSite=Lax`), logout invalidation, `429` throttle, and audit logging PASS on PostgreSQL 16 | Production TLS deployment (`DJANGO_DEBUG=False`) pending staging/prod hosting. |
| **Multi-Tenant Institutions, Memberships & Invitations** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/models.py`, `migrations/0001_initial.py` | `tenants.tests` (`4` model/scoping tests PASS on PostgreSQL 16) | Email delivery and invitation HTTP UI remain `PLANNED`. |
| **Centralized RBAC, Tenant Scoping, Dashboards & Matrix APIs** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/permission_codes.py`, `permissions.py`, `scoping.py`, `dashboard.py`, `views.py` | `tenants.tests` (`5`) + `tenants.test_rbac_security` (`5`) PASS on PostgreSQL 16 | External HRIS webhooks remain `PLANNED`. |
| **PostgreSQL 16 Integration & Forced Row-Level Security (RLS)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/rls.py`, `middleware.py`, `tenants/migrations/0002_postgresql_rls_policies.py`, `config/settings.py` | `tenants.test_postgres_rls` (`6` RLS tests) + full `29`-test Django suite PASS on PostgreSQL 16.15 (`127.0.0.1:5432`) | Dedicated DBA maintenance role (`BYPASSRLS`) documented rather than runtime; `talenttrace_user` has `rolbypassrls=False`. |
| **Student Profile, Academic Protection & Education History (`students`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/students/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0002` | Tested in `tenants.test_rbac_security` (CGPA read-only guard, `EducationRecord` verification boundary) on PostgreSQL 16 | Bulk ERP transcript import remains `PLANNED`. |
| **Evidence Vault, Attachment Validation & Review Gates (`evidence`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/evidence/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0003` | Tested in `placements.tests` + `tenants.test_rbac_security` on PostgreSQL 16 | Local media storage only; object storage & GitHub OAuth webhook sync remain `PLANNED`. |
| **3-Tier Competency Engine, Taxonomy & History (`competencies`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/competencies/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0004` | Tested (`claimed` -> `ai_inferred` -> `verified`, `CompetencyHistory` provenance, `student_id` isolation, recruiter filtering) on PostgreSQL 16 | Course catalog integration remains `PLANNED`. |
| **Practical Assessments & Question Specs (`assessments`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/assessments/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0003` | RBAC-enforced (`assessment.manage`, `attempt.submit`, `attempt.review`) | Executes in `manual_review` mode; isolated code sandbox (`assessment-runner`) is `DOCUMENTED_NOT_IMPLEMENTED`. |
| **Placement Drives, JD Intelligence & Human Gate (`placements`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/placements/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0002` | Tested in `placements.tests` + `tenants.test_rbac_security` on PostgreSQL 16 | Interviews & offer letters remain `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED`. |
| **Append-Only Hash-Chained Audit Ledger (`audit`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/audit/models.py`, `serializers.py`, `views.py`, `postgres_triggers.sql`, `migrations/0001`-`0003` | `audit.tests` + `test_audit_trigger_blocks_update_and_delete_even_inside_active_tenant` PASS on PostgreSQL 16 | Compliance export bundles remain `PLANNED`. |
| **Role-Specific Web Dashboards & Playwright E2E (`apps/web`)** | `IMPLEMENTED_AND_TESTED` | `apps/web/src/app/dashboard/{student,tpo,recruiter,admin}`, `DashboardShell.tsx`, `e2e/talenttrace.spec.ts` | `npm.cmd run lint`, `npm.cmd run build`, & **6 Playwright Chrome E2E tests PASS** | Notifications/billing/interview panels honestly display `PLANNED`/`DOCUMENTED_NOT_IMPLEMENTED`. |
| **Mobile Auth, Role Routing & Dashboards (`apps/mobile`, Flutter)** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `apps/mobile/lib/core/networking/api_client.dart`, `routing/app_router.dart`, `features/authentication/`, `features/profile/role_dashboards.dart` | `flutter analyze` (`0` issues) & `flutter test` (`2` widget/routing/401 tests PASS) | Auth, `Dio` CSRF/cookie client, multi-institution switching, and 4 role dashboards implemented; mobile CRUD forms remain `SCAFFOLDED`. |
| **7-Agent Conditional LangGraph Orchestrator (`services/agent-api`)** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `services/agent-api/app/graphs/orchestrator.py`, `agents/*.py`, `services/llm_provider.py`, `schemas/orchestration.py` | **6 `unittest` tests PASS** | Conditional routing & Pydantic schemas operational; defaults to labeled `deterministic_dev_adapter` without live `LLM_API_KEY`. |
| **Isolated Assessment Runner (`services/assessment-runner`)** | `DOCUMENTED_NOT_IMPLEMENTED` | `services/assessment-runner/README.md`, `ARCHITECTURE.md`, `docs/architecture/ASSESSMENT_SANDBOX_DESIGN.md` | None | Threat model and contracts documented; no executable sandbox container/microVM runtime exists. |
| **Shared Contracts, Redis & RabbitMQ (`packages/contracts`)** | `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED` | `packages/contracts/README.md`, `.env.example` | None | Async broker & schema exports planned for post-staging scaling. |

---

## Latest Verification Snapshot

- **PostgreSQL 16.15 (`127.0.0.1:5432`, DB `talenttrace`, user `talenttrace_user`):**
  - `manage.py check`: PASS (`0` issues)
  - `manage.py makemigrations --check --dry-run`: PASS (`No changes detected`)
  - `manage.py migrate`: PASS (applied `audit.0003` & `tenants.0002`, `FORCE ROW LEVEL SECURITY` verified active on all 15 tenant tables, `trg_audit_event_immutable` verified active on `audit_event`)
  - `manage.py test -v 2`: PASS (**29 tests in 74.435s, OK** against `test_talenttrace`)
- **Agent API (`services/agent-api`):** `python -m unittest discover -s tests -v`: PASS (**6 tests**)
- **Web (`apps/web`):** `npm.cmd run lint`, `npm.cmd run build`, & `npx.cmd playwright test`: PASS (**6 E2E tests**)
- **Mobile (`apps/mobile`):** `flutter analyze --no-pub` & `flutter test --no-pub`: PASS (**2 tests**)
