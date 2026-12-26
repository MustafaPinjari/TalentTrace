# TalentTrace Production Hardening Baseline Audit (Phase 0)

**Date:** 2026-12-26  
**Repository:** `c:\Users\mustafa\Desktop\TalentTrace`  
**Audit Scope:** Full-stack inspection prior to security hardening and agentic intelligence upgrades.

---

## 1. Inspected Components & Verified Baseline State

| Component | Baseline Implementation State | Key Verified Gaps |
|---|---|---|
| **Authentication (`accounts`)** | Custom email-first `User`, `CsrfCookieView`, `EmailLoginView`, `LogoutView`, `CurrentUserProfileView`; `SessionAuthentication`. | No login rate-limiting/throttling; production cookie (`Secure`, `HSTS`, `SSL_REDIRECT`) flags gated on `DEBUG=True`; no failed-login `AuditEvent` logging; MFA/OIDC/SAML remain `PLANNED`. |
| **RBAC (`tenants/permission_codes.py`, `permissions.py`)** | `MembershipRole` (`student`, `tp_officer`, `recruiter`, `university_admin`), 28 permission codes, `HasPermissionCode`, `resolve_verified_membership`. |Needs regression expansion covering HTTP `PUT`/`DELETE` methods, recruiter consent withdrawal re-check, and new granular intelligence endpoints. |
| **Audit Ledger (`audit/models.py`, `views.py`)** | `AuditEvent` with SHA-256 `prev_event_hash` -> `event_hash`, `verify_chain()`, ORM `.save()` guard on updates. | Lacks monotonic `sequence_number` concurrency guard, QuerySet `.update()`/`.delete()` blocks, `.delete()` guard, PostgreSQL append-only trigger SQL, and login/failure event coverage. |
| **PostgreSQL (`config/settings.py`)** | `django.db.backends.postgresql` configured via `.env` (`POSTGRES_PORT=5433`, `POSTGRES_DB=talenttrace_dev`, `POSTGRES_USER=talenttrace`). | Live connection **BLOCKED**: host PostgreSQL returns `FATAL: password authentication failed for user "talenttrace"` (superuser provisioning required); `ATOMIC_REQUESTS` & `CONN_HEALTH_CHECKS` not yet enabled. |
| **Domain Models (`students`, `evidence`, `competencies`, `assessments`, `placements`)** | Core relational models, migrations, APIs, and `seed_demo` exist; `StudentProfileUpdateSerializer` protects academic fields. | Missing `EducationRecord`, evidence file attachment/rejection reasons, 3-tier competency provenance (`claimed` / `ai_inferred` / `human_verified`) + taxonomy, assessment questions/sandbox spec, and explainable JD analysis. |
| **Agent API (`services/agent-api`)** | FastAPI + compiled 6-node `StateGraph` returning deterministic keyword/rule responses (`5` unit tests pass). | Linear unconditional graph (`START -> ... -> END`), regex keyword rules only, no LLM provider abstraction, no Pydantic structured node outputs, no conditional routing, no checkpointing/retries. |
| **Web (`apps/web`)** | Next.js 16 App Router with `/`, `/dashboard`, `/dashboard/{student,tpo,recruiter,admin}`, `DashboardShell` role guard; `eslint` + `next build` pass. | Zero Playwright E2E browser tests; student/TPO/recruiter/admin views lack full agentic explainability (what/why/how/evidence), education history, and taxonomy/provenance views. |
| **Mobile (`apps/mobile`)** | Flutter 3.47 (`flutter_riverpod`, `go_router`, `dio`) with static `InitialOverviewScreen` (`flutter analyze` + 1 widget test pass). | No authentication, no cookie/CSRF `Dio` session client, no `/accounts/me/` role resolution, no institution switcher, no role dashboard screens. |

---

## 2. Preserved Repository Constraints

- Existing `MembershipRole` string values (`student`, `tp_officer`, `recruiter`, `university_admin`) preserved unchanged.
- Existing Django migrations (`accounts/0001`-`0002`, `tenants/0001`, `students/0001`, `evidence/0001`-`0002`, `competencies/0001`-`0003`, `assessments/0001`-`0002`, `placements/0001`-`0002`, `audit/0001`) preserved intact.
- Local `.env` files left untouched; zero credentials printed or committed.
