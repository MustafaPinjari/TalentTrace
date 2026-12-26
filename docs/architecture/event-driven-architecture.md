# Event-Driven Architecture

> **Status:** `PLANNED` / `DOCUMENTED_NOT_IMPLEMENTED`. Current baseline uses synchronous HTTP/REST endpoints in `services/core-api` and `services/agent-api`; RabbitMQ, outbox publishing, and asynchronous consumers do not exist yet.

![Event-Driven Architecture](../../assets/architecture/event-driven-architecture.svg)

## Phased Messaging Strategy

1. **Current Phase (Synchronous HTTP Baseline):** `services/core-api` exposes `/api/v1/health/`, `/api/v1/accounts/*`, and `/api/v1/tenants/*`; `services/agent-api` exposes `/health` and `/api/v1/orchestration/graph`. Inter-service HTTP orchestration calls between `core-api` and `agent-api` are `PLANNED`.
2. **Future Async Phase (RabbitMQ — `PLANNED`):** Long-running evidence ingestion, assessment callbacks, and cohort re-scoring will transition to versioned domain events documented in `packages/contracts/`.

## Planned Event Catalog

| Event Name | Producer | Consumer(s) | Status |
|---|---|---|---|
| `evidence.submitted.v1` | `core-api` | `agent-api` | `PLANNED` |
| `competency.verified.v1` | `core-api` | `web` / `mobile` notifications, `audit` | `PLANNED` |
| `assessment.completed.v1` | `assessment-runner` | `core-api` | `DOCUMENTED_NOT_IMPLEMENTED` |
| `placement.approval_recorded.v1` | `core-api` | `audit`, notifications | `PLANNED` |
