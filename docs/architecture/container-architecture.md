# Container Architecture

> **Status:** Containers initialized (`web`, `mobile`, `core-api`, `agent-api`); `assessment-runner`, Redis, and RabbitMQ are **Planned / Proposed architecture**.

## Container Inventory

| Container | Runtime | Responsibility | Status |
|---|---|---|---|
| `apps/web` | Node.js / Next.js | Multi-role web dashboard & landing surface | **Implemented** (scaffold + landing) |
| `apps/mobile` | Flutter / Dart | Student mobile companion | **Implemented** (scaffold + overview) |
| `services/core-api` | Python / Django DRF | Auth, tenants, domain state, approvals, audit | **Implemented** (base + health/docs) |
| `services/agent-api` | Python / FastAPI + LangGraph | Coordinated multi-agent reasoning workflows | **Implemented** (graph + health/docs) |
| `services/assessment-runner` | Isolated Sandbox Runtime | Untrusted practical assessment execution | **Proposed architecture** |
| PostgreSQL | Local Host Service | Primary relational store & audit ledger | **Planned** (local server required) |
| Redis | Local Host Service | Ephemeral cache & LangGraph checkpoints | **Planned** |
| RabbitMQ | Local Host Service | Async domain event broker | **Planned** |

## Container Interaction Diagram

```mermaid
flowchart TB
  Web["apps/web (Next.js)"]
  Mobile["apps/mobile (Flutter)"]
  Core["services/core-api (Django DRF :8000)"]
  Agent["services/agent-api (FastAPI + LangGraph :8001)"]
  Runner["services/assessment-runner (Planned)"]
  PG[("PostgreSQL :5432")]
  Redis[("Redis :6379 (Planned)")]
  RMQ(["RabbitMQ :5672 (Planned)"])

  Web -->|REST / JSON| Core
  Mobile -->|Dio REST / JSON| Core
  Core -->|Orchestration Requests| Agent
  Core -.->|Signed Assessment Jobs| Runner
  Core --> PG
  Agent -.->|Checkpoints| Redis
  Core -.->|Domain Events| RMQ
  RMQ -.->|Async Tasks| Agent
```
