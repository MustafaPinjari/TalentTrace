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
| **Custom Email-First User Model & Profile** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/models.py`, `admin.py`, `migrations/0001`-`0002` | `accounts.tests` (`7` tests on SQLite) | Verified on SQLite test DB; live PostgreSQL verification pending role setup. |
| **Session Auth, CSRF, Cookies, Throttling & Auth Audit** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/views.py`, `config/settings.py` | Cookie flags (`HttpOnly`, `SameSite=Lax`), logout invalidation, `429` throttle, and audit logging tested | Session auth only; institutional SSO (OIDC/SAML) and MFA remain `PLANNED`. |
| **Multi-Tenant Institutions, Memberships & Invitations** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/models.py`, `migrations/0001_initial.py` | `tenants.tests` (`4` model/scoping tests) | SHA-256 invitation token hashing; email dispatch and invitation HTTP endpoints remain `PLANNED`. |
| **Centralized RBAC, Tenant Scoping, Dashboards & Matrix APIs** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/permission_codes.py`, `permissions.py`, `scoping.py`, `dashboard.py`, `views.py` | `tenants.tests` (`5`) + `tenants.test_rbac_security` (`5`) | Verified on SQLite test DB; PostgreSQL Row-Level Security (RLS) is `NOT_IMPLEMENTED`. |
| **PostgreSQL 16/19 Backend Configuration & Scripts** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `services/core-api/config/settings.py`, `scripts/setup-postgres.sql`, `scripts/setup-postgres.bat` | `manage.py check` passes; live auth blocked | Host `talenttrace@127.0.0.1:5433` fails password auth; superuser role provisioning `BLOCKED`. |
| **Student Profile, Academic Protection & Education History (`students`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/students/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0002` | Tested in `tenants.test_rbac_security` (CGPA read-only guard, `EducationRecord` verification boundary) | Bulk ERP transcript import remains `PLANNED`. |
| **Evidence Vault, Attachment Validation & Review Gates (`evidence`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/evidence/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0003` | Tested in `placements.tests` + `tenants.test_rbac_security` (unsafe `.html` rejected, SHA-256 fingerprint, `rejected` reason, consent/verified recruiter filter) | Local media storage only; S3/object storage & GitHub OAuth webhook sync remain `PLANNED`. |
| **3-Tier Competency Engine, Taxonomy & History (`competencies`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/competencies/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0004` | Tested (`claimed` -> `ai_inferred` -> `verified`, `CompetencyHistory` provenance, `student_id` isolation, recruiter hidden unverified/gaps) | Personalized course curriculum integration remains `PLANNED`. |
| **Practical Assessments & Question Specs (`assessments`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/assessments/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0003` | Configured & RBAC-enforced (`assessment.manage`, `attempt.submit`, `attempt.review`) | Executes in `manual_review` mode; isolated code sandbox (`assessment-runner`) is `DOCUMENTED_NOT_IMPLEMENTED`. |
| **Placement Drives, JD Intelligence & Human Gate (`placements`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/placements/models.py`, `serializers.py`, `views.py`, `migrations/0001`-`0002` | Tested in `placements.tests` + `tenants.test_rbac_security` (JD agent, ownership, consent withdrawal, mandatory human decision) | Interviews & offer letters remain `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED`. |
| **Append-Only Hash-Chained Audit Ledger (`audit`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/audit/models.py`, `serializers.py`, `views.py`, `postgres_triggers.sql`, `migrations/0001`-`0002` | `audit.tests` (`sequence_number`, ORM `.save`/`.delete`/QuerySet `.update`/`.delete` blocks, SQL tamper detection via `verify_chain()`) | Live PostgreSQL trigger application pending PostgreSQL provisioning. |
| **Role-Specific Web Dashboards & Playwright E2E (`apps/web`)** | `IMPLEMENTED_AND_TESTED` | `apps/web/src/app/dashboard/{student,tpo,recruiter,admin}`, `DashboardShell.tsx`, `e2e/talenttrace.spec.ts` | `npm.cmd run lint`, `npm.cmd run build`, & **6 Playwright Chrome E2E tests PASS** (SQLite demo servers) | Verified against SQLite test/demo servers; notifications/billing/interview panels honestly display `PLANNED`/`DOCUMENTED_NOT_IMPLEMENTED`. |
| **Mobile Auth, Role Routing & Dashboards (`apps/mobile`, Flutter)** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `apps/mobile/lib/core/networking/api_client.dart`, `routing/app_router.dart`, `features/authentication/`, `features/profile/role_dashboards.dart` | `flutter analyze` (`0` issues) & `flutter test` (`2` widget/routing/401 tests PASS) | Auth, `Dio` CSRF/cookie client, multi-institution switching, and 4 role dashboards implemented; granular mobile CRUD forms remain `SCAFFOLDED`. |
| **7-Agent Conditional LangGraph Orchestrator (`services/agent-api`)** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `services/agent-api/app/graphs/orchestrator.py`, `agents/*.py`, `services/llm_provider.py`, `schemas/orchestration.py` | **6 `unittest` tests PASS** (7-node graph, conditional routing, `/analyze-job`, structured gaps, `MemorySaver` checkpointer) | Conditional routing & Pydantic schemas operational; defaults to labeled `deterministic_dev_adapter` without live `LLM_API_KEY`. |
| **Isolated Assessment Runner (`services/assessment-runner`)** | `DOCUMENTED_NOT_IMPLEMENTED` | `services/assessment-runner/README.md`, `ARCHITECTURE.md`, `docs/architecture/ASSESSMENT_SANDBOX_DESIGN.md` | None | Threat model and contracts documented; no executable sandbox container/microVM runtime exists. |
| **Shared Contracts, Redis & RabbitMQ (`packages/contracts`)** | `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED` | `packages/contracts/README.md`, `.env.example` | None | Async broker & schema exports planned for post-PostgreSQL scaling. |

---

## Latest Verification Snapshot (Post-Final-Edit)

- **Core API (`services/core-api`, `config.settings_test`):**
  - `manage.py check --settings=config.settings_test`: PASS (`0` issues)
  - `manage.py makemigrations --check --dry-run --settings=config.settings_test`: PASS (`No changes detected`)
  - `manage.py spectacular --validate --fail-on-warn --settings=config.settings_test`: PASS (`0` errors, `0` warnings)
  - `manage.py test --settings=config.settings_test -v 2`: PASS (**23 tests in 38.050s, OK**)
  - PostgreSQL (`127.0.0.1:5433`): **BLOCKED** (`password authentication failed for user "talenttrace"`)
- **Agent API (`services/agent-api`):** `python -m unittest discover -s tests -v`: PASS (**6 tests in 5.107s, OK**)
- **Web (`apps/web`):** `npm.cmd run lint` (`0` errors), `npm.cmd run build` (PASS across all 6 routes), `npx.cmd playwright test --reporter=list`: PASS (**6 E2E tests in 15.6s**)
- **Mobile (`apps/mobile`):** `flutter analyze --no-pub` (`No issues found!`), `flutter test --no-pub`: PASS (**2 tests passed**)
