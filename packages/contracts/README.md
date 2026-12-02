# TalentTrace Contracts (`packages/contracts`)

Shared API schemas, OpenAPI exports, and domain event payload contracts exchanged between:

- `apps/web` (Next.js)
- `apps/mobile` (Flutter)
- `services/core-api` (Django REST Framework)
- `services/agent-api` (FastAPI + LangGraph)
- `services/assessment-runner` (Planned isolated assessment execution service)

## Planned Subdirectories

- `openapi/` — Exported OpenAPI schemas from `core-api` and `agent-api`
- `events/` — Versioned event schemas (e.g., `evidence.submitted.v1`, `competency.verified.v1`, `placement.approval_requested.v1`)
- `assessment/` — Request/response contracts for `assessment-runner`

> **Status:** Scaffolded. Contracts will be populated as domain endpoints and event payloads are finalized.
