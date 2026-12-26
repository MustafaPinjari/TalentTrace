# Container Architecture

> **Status Summary:** `core-api` (`accounts` & `tenants`) is `IMPLEMENTED_AND_TESTED` on SQLite test settings (`PostgreSQL 16` integration is `IMPLEMENTED_NOT_FULLY_VERIFIED`); `apps/web`, `apps/mobile` (Flutter), `services/agent-api`, and the remaining six Django apps are `SCAFFOLDED`; `services/assessment-runner` is `DOCUMENTED_NOT_IMPLEMENTED`; Redis and RabbitMQ are `PLANNED`.

## Container Inventory

| Container | Runtime | Responsibility | Status |
|---|---|---|---|
| `services/core-api` (`accounts`, `tenants`) | Python / Django DRF (`:8000`) | Email-first user identity, session auth, multi-tenant institutions, memberships, RBAC permissions | `IMPLEMENTED_AND_TESTED` (SQLite test DB) |
| `services/core-api` (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) | Python / Django DRF | Domain data models, placement approvals, audit ledger | `SCAFFOLDED` (empty app boilerplate) |
| `apps/web` | Node.js / Next.js (`:3000`) | Multi-role web dashboard & landing surface | `SCAFFOLDED` (landing page + health client) |
| `apps/mobile` | Flutter / Dart | Student mobile companion (Riverpod, Dio, GoRouter) | `SCAFFOLDED` (overview shell; no Expo) |
| `services/agent-api` | Python / FastAPI + LangGraph (`:8001`) | Coordinated multi-agent reasoning workflows | `SCAFFOLDED` (static 6-node graph + `/health`, `/docs`) |
| `services/assessment-runner` | Isolated Sandbox Runtime | Untrusted practical assessment execution | `DOCUMENTED_NOT_IMPLEMENTED` (JSON contracts & threat model only) |
| PostgreSQL 16 | Local Host Service (`:5432`) | Primary relational store | `IMPLEMENTED_NOT_FULLY_VERIFIED` (configured in `settings.py`; local role/DB provisioning pending) |
| Redis | Local Host Service (`:6379`) | Ephemeral cache & LangGraph checkpoints | `PLANNED` |
| RabbitMQ | Local Host Service (`:5672`) | Async domain event broker | `PLANNED` |

## Container Interaction Diagram

```mermaid
flowchart TB
  Web["apps/web (Next.js — SCAFFOLDED)"]
  Mobile["apps/mobile (Flutter — SCAFFOLDED)"]
  Core["services/core-api (Django DRF :8000<br/>accounts &amp; tenants IMPLEMENTED_AND_TESTED;<br/>6 domain apps SCAFFOLDED)"]
  Agent["services/agent-api (FastAPI + LangGraph :8001 — SCAFFOLDED)"]
  Runner["services/assessment-runner (DOCUMENTED_NOT_IMPLEMENTED)"]
  PG[("PostgreSQL 16 :5432<br/>(IMPLEMENTED_NOT_FULLY_VERIFIED)")]
  Redis[("Redis :6379 (PLANNED)")]
  RMQ(["RabbitMQ :5672 (PLANNED)"])

  Web -. "API integration (PLANNED)" .-> Core
  Mobile -. "Dio API integration (PLANNED)" .-> Core
  Core -. "Orchestration calls (PLANNED)" .-> Agent
  Core -. "Signed assessment jobs (DOCUMENTED_NOT_IMPLEMENTED)" .-> Runner
  Core -->|"Configured via env (SQLite used in tests)"| PG
  Agent -. "Checkpoints (PLANNED)" .-> Redis
  Core -. "Domain events (PLANNED)" .-> RMQ
  RMQ -. "Async tasks (PLANNED)" .-> Agent
```
