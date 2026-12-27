# TalentTrace Implementation Status Matrix

This document is the authoritative inventory of what genuinely exists in the TalentTrace repository versus what is blocked by external runtime/credential dependencies or remains planned.

## Status Definitions

| Status | Meaning |
|---|---|
| `IMPLEMENTED_AND_TESTED` | Functionality exists in source code and passes automated tests in our verified workspace. |
| `IMPLEMENTED_NOT_FULLY_VERIFIED` | Code and unit tests exist, but live container/external provider integration cannot execute locally due to missing runtime or credentials. |
| `BLOCKED_BY_EXTERNAL_DEPENDENCY` | Adapter/protocol integration exists, while external daemon/credentials (`Docker`, `Redis`, `GitHub OAuth`, `LLM_API_KEY`, `SMTP`) are not provisioned in the local environment. |
| `PLANNED` | Future functionality without executable implementation (e.g., MFA/OIDC SSO, SaaS subscription billing). |

---

## Master Feature & Module Status

| Feature | Status | Source Code | Tests | Known Gaps / External Boundaries |
|---|---|---|---|---|
| **Identity, Auth, CSRF, Cookies & Audit Ledger** | `IMPLEMENTED_AND_TESTED` | `accounts/*`, `audit/*` (`postgres_triggers.sql`) | Verified in PostgreSQL 16 (`72`-test suite) & SQLite | Institutional OIDC/SAML SSO & TOTP/WebAuthn MFA remain `PLANNED`. |
| **PostgreSQL 16 Multi-Tenancy, RBAC, Signed RLS & Composite FKs** | `IMPLEMENTED_AND_TESTED` | `tenants/rls.py`, `middleware.py`, `permission_codes.py`, `tenants/migrations/0002`-`0006` | All `72` Core API tests PASS on PostgreSQL 16.15 (`FORCE RLS` across 24 tenant tables) | Live 3-role DB ownership cutover paused per operator freeze (`talenttrace_user` still active dev role). |
| **Domain Modules (`students`, `evidence`, `competencies`, `assessments`, `badges`, `placements`)** | `IMPLEMENTED_AND_TESTED` | Core API + PostgreSQL 16 `FORCE RLS` across 26 tenant tables | **75/75** Core API tests PASS on PostgreSQL 16 (`0` failures, `0` skips) | Local filesystem media storage only; object storage/ERP sync remain `PLANNED`. |
| **Phase 3A: Competency Verification Lifecycle & Appeals** | `IMPLEMENTED_AND_TESTED` | `competencies/models.py` (`ALLOWED_TRANSITIONS`, `transition_to`), `views.py` | `competencies.tests` (PG16 & SQLite) | Enforces `claimed -> ai_inferred -> assessment_pending -> assessed -> pending_human_approval -> verified`, blocking certificate/AI auto-verification. |
| **Phase 3A/3B: QuestionBank & Randomized Assessments + Code Defense** | `IMPLEMENTED_AND_TESTED` | `assessments/{models.py,engine.py,plagiarism.py,views.py}` | `assessments.tests` (PG16 & SQLite) + Agent API `7` tests | AI question generation & Code Defense default to `deterministic_dev_adapter` when `LLM_API_KEY` is unset. |
| **Phase 3B: Isolated Assessment Runner (`:8002`) & AST Plagiarism** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `services/assessment-runner/app/{main.py,security.py,sandbox.py,ast_plagiarism.py}` | `services/assessment-runner` (`7` tests PASS) + HMAC callback test in Core API (`PG16`) | Hardened Docker execution flags & AST plagiarism verified by unit tests; live container execution blocked until Docker daemon is installed (`runner_error` refusal enforced with no unsafe host fallback). |
| **Phase 3C: Durable Background Queue (`ops`) & Redis Adapter** | `IMPLEMENTED_AND_TESTED` / `BLOCKED_BY_EXTERNAL_DEPENDENCY` | `services/core-api/ops/{models.py,queue.py,middleware.py,views.py,management/commands/run_worker.py}` | `ops.tests` PASS (PostgreSQL 16 & SQLite) | PostgreSQL/DB-backed durable `BackgroundJob` queue, retry/dead-letter, `/api/v1/health/ready/`, and `X-Correlation-ID` pass; optional Redis TCP RESP ping reports disabled/unreachable unless Redis is running locally. |
| **Phase 3C: GitHub OAuth Token Encryption & Repo Linking** | `IMPLEMENTED_AND_TESTED` / `BLOCKED_BY_EXTERNAL_DEPENDENCY` | `services/core-api/integrations/{models.py,crypto.py,github_client.py,views.py}` | `integrations.tests` PASS (Fernet/HMAC token crypto, signed state, `503` unconfigured guard) | Live GitHub OAuth token exchange requires `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. |
| **Phase 3D: Multi-Round Interviews, Offers & Idempotent Notifications** | `IMPLEMENTED_AND_TESTED` | `placements/models.py` (`InterviewRound`, `PlacementOffer`), `notifications/*` | `placements.tests` + `notifications.tests` PASS (PG16 & SQLite) | In-app notifications & idempotent keys pass; external SMTP email delivery requires `EMAIL_BACKEND` / SMTP credentials. |
| **Phase 3D: Institutional Reporting & Genuine CSV / `.xlsx` Exports** | `IMPLEMENTED_AND_TESTED` | `services/core-api/placements/reports.py` | Verified OpenXML ZIP `.xlsx` & CSV export tests in `placements.tests` | Accredited regulatory templates (NAAC/NIRF) & SaaS billing remain `PLANNED`. |
| **Agent API Orchestrator (`services/agent-api`)** | `IMPLEMENTED_AND_TESTED` | `services/agent-api/app/{api/routes.py,services/llm_provider.py,services/assessment_ai.py,graphs/orchestrator.py}` | `tests/test_health_and_graph.py` (`7` tests PASS) | Uses `deterministic_dev_adapter` unless live `LLM_API_KEY` is configured. |
| **Next.js Web Portal (`apps/web`)** | `IMPLEMENTED_AND_TESTED` | `apps/web/src/features/*` (`StudentAssessmentHub.tsx`, `Phase3SharedPanels.tsx`), `e2e/talenttrace.spec.ts` | `npm run lint`, `npm run build`, & **9 Playwright E2E tests PASS** | Security Settings (`MFA`/`SSO`) remains clearly labeled `PLANNED`. |
| **Flutter Mobile App (`apps/mobile`)** | `IMPLEMENTED_AND_TESTED` | `apps/mobile/lib/{models,core,features,shared}` | `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`4/4` PASS), `flutter build web --no-pub` PASS | Android APK device build was not executed; Web compilation and 4 widget/E2E tests verified. |

---

## Latest Verification Snapshot (Post-Final-Edit)

- **Core API PostgreSQL 16.15 (`127.0.0.1:5432`, DB `talenttrace`):** `manage.py test -v 1` -> **75 tests PASS** (`0` failures, `0` skips).
- **Core API SQLite compatibility (`config.settings_test`):** `manage.py makemigrations --check --dry-run` (`No changes detected`) & `manage.py test --settings=config.settings_test --exclude-tag=postgres_rls -v 1` -> **72 tests discovered, 52 passed, 20 `postgres_rls` skipped, OK**.
- **Assessment Runner (`services/assessment-runner`):** `python -m unittest discover -s tests -v` -> **7/7 tests PASS**.
- **Agent API (`services/agent-api`):** `python -m unittest discover -s tests -v` -> **7/7 tests PASS**.
- **Web (`apps/web`):** `npm.cmd run lint`, `npm.cmd run build`, & `npx.cmd playwright test` (against `web:3000 -> core:8000 -> agent:8001 -> runner:8002`) -> **9/9 Playwright E2E tests PASS**.
- **Mobile (`apps/mobile`):** `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (**4/4 tests PASS**), & `flutter build web --no-pub` (PASS).
