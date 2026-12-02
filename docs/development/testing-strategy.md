# Testing Strategy

> **Status:** Initial smoke & structural checks **Implemented**; comprehensive domain/integration test suites are **Planned**.

## Current Baseline Checks

| Application | Command | Scope Covered Today |
|---|---|---|
| `apps/web` | `npm run lint && npm run build` | ESLint, TypeScript compilation, Next.js App Router production build |
| `apps/mobile` | `flutter analyze && flutter test` | Dart static analysis (`flutter_lints`) and initial `TalentTraceApp` widget test |
| `services/core-api` | `python manage.py check` | Django system checks, custom user model & DRF/Spectacular config |
| `services/agent-api` | `python -m unittest discover -s tests -v` | FastAPI `/health`, `/docs`, `/api/v1/orchestration/graph`, and LangGraph `requires_human_approval` guard |

## Planned Expansion

- **Core API:** Tenant isolation tests, RBAC permission matrix tests, hash-chain audit integrity tests.
- **Agent API:** Deterministic mocked-LLM graph state transition tests and governance rejection tests.
- **Web / Mobile:** Component tests and API contract validation against `packages/contracts/`.
