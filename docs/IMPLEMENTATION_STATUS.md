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
| **Custom Email-First User Model & Profile** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/models.py`, `admin.py`, `migrations/0001_initial.py`, `0002_*` | 5 tests in `services/core-api/accounts/tests.py` (SQLite test DB) | Verified on SQLite test DB only; PostgreSQL migration/runtime verification pending. |
| **Session Auth & Profile API (`/csrf/`, `/login/`, `/logout/`, `/me/`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/views.py`, `serializers.py`, `urls.py` | `accounts.tests.CustomUserModelAndAuthTests` (SQLite test DB) | Session auth only; JWT, institutional SSO (OIDC/SAML), MFA, and rate limiting are `PLANNED`. |
| **Multi-Tenant Institutions, Memberships & Invitations** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/models.py`, `admin.py`, `migrations/0001_initial.py` | 4 tests in `tenants.tests.MultiTenantModelsAndScopingTests` | Invitation token hashing uses SHA-256 (`token_hash`); email delivery and invitation HTTP endpoints are not implemented. |
| **Centralized RBAC, Tenant Scoping, Dashboard & Matrix APIs** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/permission_codes.py`, `permissions.py`, `scoping.py`, `dashboard.py`, `views.py`, `urls.py` | 9 tests across `tenants.tests` + `tenants.test_rbac_security` (SQLite test DB) | Verified via `APIClient` on SQLite test DB; PostgreSQL Row-Level Security (RLS) is `PLANNED`. |
| **PostgreSQL Backend Configuration** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `services/core-api/config/settings.py`, `services/core-api/.env.example` | `manage.py check` passes; direct PostgreSQL auth failed | Host `talenttrace` role/DB auth pending on port `5433`; migrations & tests against PostgreSQL pending. |
| **Core API Health & OpenAPI Docs (`/health/`, `/schema/`, `/docs/`, `/redoc/`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/config/urls.py` | `manage.py spectacular --validate --fail-on-warn` passes (`0` errors, `0` warnings) | Live PostgreSQL verification pending. |
| **Student Dossier & Consent Management (`students`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/students/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001_initial.py` | Covered in `placements.tests` and `tenants.test_rbac_security` (CGPA read-only guard, consent filter) | Transcript/education history models and bulk CSV/ERP roster import are `PLANNED`. |
| **Evidence Vault & SHA-256 Fingerprinting (`evidence`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/evidence/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001`-`0002` | Covered in `placements.tests` and `tenants.test_rbac_security` (verified-only recruiter view) | Stores metadata + URL + SHA-256 fingerprint only; file blob storage and live GitHub OAuth ingestion are `PLANNED`. |
| **Competency Claims & Skill-Gap Endpoints (`competencies`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/competencies/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001`-`0003` | Covered in `placements.tests` and `tenants.test_rbac_security` (`student_id` isolation & recruiter GAP hiding) | Skill-gap & learning paths use `agent-api` deterministic matching or local fallback; adaptive curriculum DB is `PLANNED`. |
| **Practical Assessments (`assessments`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/assessments/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001`-`0002` | RBAC permissions configured (`assessment.manage`, `attempt.submit`, `attempt.review`) | Submission links & human grading work; automated sandbox grading execution (`assessment-runner`) is `DOCUMENTED_NOT_IMPLEMENTED`. |
| **Placement Drives & Human-Approved Shortlisting (`placements`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/placements/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001`-`0002` | Covered in `placements.tests` + `tenants.test_rbac_security` (drive ownership, human gate, consent filter) | Interviews, panel feedback, and offer letters are `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED`. |
| **Hash-Chained Audit Ledger (`audit`)** | `IMPLEMENTED_AND_TESTED` | `services/core-api/audit/models.py`, `serializers.py`, `views.py`, `urls.py`, `migrations/0001_initial.py` | `audit.tests.AuditHashChainTests` + ORM immutability test in `tenants.test_rbac_security` | SQLite-backed hash chain (`verify_chain`) works; external timestamping, compliance exports, and PostgreSQL trigger enforcement are `PLANNED`. |
| **Role-Specific Web Dashboards (`apps/web`)** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `apps/web/src/app/dashboard/{page.tsx,student,tpo,recruiter,admin}`, `components/layout/DashboardShell.tsx`, `features/*`, `services/talenttrace.ts` | `npm.cmd run lint` (`0` errors) and `npm.cmd run build` pass across all 6 routes | Browser E2E automation (Playwright/Cypress) not implemented; interview/offer/notification/billing UI tabs show honest status panels. |
| **Mobile Companion Shell (`apps/mobile`, Flutter)** | `SCAFFOLDED` | `apps/mobile/lib/main.dart`, `app/`, `core/`, empty `features/*` | `flutter analyze` and `flutter test` verified (smoke test) | Uses **Flutter** (Riverpod, Dio, GoRouter); no authentication flow, role routing, or domain screens yet. |
| **Agent API & LangGraph Orchestrator (`services/agent-api`)** | `SCAFFOLDED` | `services/agent-api/app/main.py`, `api/routes.py`, `graphs/orchestrator.py`, `agents/*.py` | `5` tests in `services/agent-api/tests/test_health_and_graph.py` PASS | Compiled 6-node `StateGraph` + deterministic rule-based endpoints (`/analyze-evidence`, `/skill-gap`, `/advisory-shortlist`); live LLM inference is `PLANNED`. |
| **Isolated Assessment Runner (`services/assessment-runner`)** | `DOCUMENTED_NOT_IMPLEMENTED` | `services/assessment-runner/README.md`, `ARCHITECTURE.md`, `contracts/*.json` | None | Threat model and JSON schemas only; no executable sandbox service exists. |
| **Shared Contracts (`packages/contracts`)** | `DOCUMENTED_NOT_IMPLEMENTED` | `packages/contracts/README.md` | None | README placeholder only; exported OpenAPI/event contract files are not generated into this package yet. |
| **Redis, RabbitMQ & Production Security Hardening (JWT, MFA, Rate Limiting, TLS, RLS)** | `PLANNED` | Env placeholders in `.env.example` only | None | Required before any production deployment. |

---

## Verification Evidence Snapshot (Current Audit Baseline)

- **Core API (`services/core-api`):**
  - `python manage.py check --settings=config.settings_test`: PASS (`0` issues)
  - `python manage.py makemigrations --check --dry-run --settings=config.settings_test`: PASS (`No changes detected`)
  - `python manage.py spectacular --validate --fail-on-warn --settings=config.settings_test`: PASS (`0` errors, `0` warnings)
  - `python manage.py test --settings=config.settings_test -v 2`: PASS (**20 tests on SQLite test DB**)
  - PostgreSQL live DB connection/migration (`127.0.0.1:5433`): **PENDING** (`password authentication failed for user "talenttrace"`).
- **Agent API (`services/agent-api`):** `python -m unittest discover -s tests -v`: PASS (**5 tests**).
- **Web (`apps/web`):** `npm.cmd run lint` and `npm.cmd run build`: PASS (`0` lint errors; built `/`, `/dashboard`, `/dashboard/student`, `/dashboard/tpo`, `/dashboard/recruiter`, `/dashboard/admin`).
- **Mobile (`apps/mobile`):** Re-verified via `flutter analyze` and `flutter test` (`SCAFFOLDED`).
