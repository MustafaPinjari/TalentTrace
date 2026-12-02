# System Overview

**Project:** TalentTrace — Agentic Placement Intelligence & Verified Competency Platform  
**Team:** Team Chaos (Quasar 5.0 – PS03)

## Status Legend

- **Implemented:** Initialized and runnable in the repository today.
- **In progress:** Scaffolded at the module/app level; business logic pending.
- **Planned:** Scheduled for upcoming implementation phases.
- **Proposed architecture:** Target design subject to architectural review.

## Architectural Summary

TalentTrace is structured as a multi-service monorepo separating user-facing clients, an authoritative relational system of record, an advisory multi-agent orchestration service, and a planned isolated execution runner:

| Component | Path | Technology | Status |
|---|---|---|---|
| Web Portal | `apps/web` | Next.js 16, TypeScript, Tailwind CSS | **Implemented** (landing & API client layer) |
| Mobile Companion | `apps/mobile` | Flutter 3, Riverpod, GoRouter, Dio | **Implemented** (shell, theme, router, overview screen) |
| Core API | `services/core-api` | Django 6, DRF, drf-spectacular, PostgreSQL | **Implemented** (custom user model, 8 domain apps, `/api/v1/health/`, `/api/docs/`) |
| Agent API | `services/agent-api` | FastAPI, LangGraph, Pydantic | **Implemented** (compiled 6-node `StateGraph`, `/health`, `/docs`) |
| Assessment Runner | `services/assessment-runner` | Isolated Sandbox Contracts | **Proposed architecture** (contracts & threat model only) |
| Shared Contracts | `packages/contracts` | OpenAPI / JSON Schemas | **Planned** |

## Core Architectural Invariants

1. **Single Authoritative System of Record:** Only `services/core-api` writes directly to PostgreSQL.
2. **Advisory-Only AI:** `services/agent-api` produces verification signals, skill-gap analyses, learning paths, and ranked shortlists, but **never** makes final student eligibility or placement decisions.
3. **Human-in-the-Loop Approval:** Placement officers and institutional reviewers hold final approval authority in `services/core-api`, recorded in `audit`.
4. **Multi-Tenant Isolation:** Every institutional dataset is scoped by institution tenant boundaries.
5. **Local-First Runtime (No Docker):** All services run directly on host runtimes with separate Python virtual environments and locally installed PostgreSQL.

![High-Level System Architecture](../../assets/architecture/system-architecture.svg)
