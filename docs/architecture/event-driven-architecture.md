# Event-Driven Architecture

> **Status:** **Proposed architecture / Planned**. Current baseline uses synchronous HTTP calls between services; RabbitMQ will be introduced only when asynchronous worker pipelines begin.

![Event-Driven Architecture](../../assets/architecture/event-driven-architecture.svg)

## Phased Messaging Strategy

1. **Current Phase (Synchronous Baseline):** `core-api` and `agent-api` expose direct REST/JSON endpoints (`/api/v1/health/`, `/api/v1/orchestration/graph`) with explicit OpenAPI schemas.
2. **Future Async Phase (RabbitMQ):** Long-running evidence ingestion, assessment callbacks, and cohort re-scoring will transition to versioned domain events documented in `packages/contracts/`.

## Planned Event Catalog

| Event Name | Producer | Consumer(s) | Status |
|---|---|---|---|
| `evidence.submitted.v1` | `core-api` | `agent-api` | **Planned** |
| `competency.verified.v1` | `core-api` | `web` / `mobile` notifications, `audit` | **Planned** |
| `assessment.completed.v1` | `assessment-runner` | `core-api` | **Proposed architecture** |
| `placement.approval_recorded.v1` | `core-api` | `audit`, notifications | **Planned** |
