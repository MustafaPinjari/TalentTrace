# System Overview

**Project:** TalentTrace — Agentic Placement Intelligence & Verified Competency Platform  
**Team:** Team Chaos (Quasar 5.0 – PS03)  
**Authoritative Inventory:** See [Implementation Status Matrix](../IMPLEMENTATION_STATUS.md).

## Status Classification

All architecture and module documents use the following standardized statuses:

- `IMPLEMENTED_AND_TESTED` — Functionality exists and relevant automated tests pass.
- `IMPLEMENTED_NOT_FULLY_VERIFIED` — Code or configuration exists, but target-environment integration or verification remains incomplete.
- `SCAFFOLDED` — Directories, interfaces, basic structures, or graph topology exist without business functionality.
- `DOCUMENTED_NOT_IMPLEMENTED` — Architecture or specifications exist without executable implementation.
- `PLANNED` — Future functionality without meaningful implementation.

## Architectural Summary

TalentTrace is structured as a multi-service monorepo separating presentation clients, an authoritative Django REST Framework backend (`services/core-api`), a FastAPI + LangGraph orchestration service (`services/agent-api`), and a planned isolated execution runner (`services/assessment-runner`).

**Current Implementation Reality:** Only the **Database and Identity Foundation (Phase 2.1)** inside `services/core-api` (`accounts` and `tenants`) is implemented and tested (`14` tests passing on SQLite test settings; live PostgreSQL 16 integration pending). The remaining six Django domain apps (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`), the frontend portals (`apps/web`, `apps/mobile`), and `services/agent-api` are scaffolds only.

| Component | Path | Technology | Status |
|---|---|---|---|
| Core API — Identity & Multi-Tenancy (`accounts`, `tenants`) | `services/core-api` | Django 6.1, DRF 3.18, `drf-spectacular` | `IMPLEMENTED_AND_TESTED` (SQLite test DB) |
| Core API — PostgreSQL 16 Integration | `services/core-api/config/settings.py` | `psycopg[binary]`, `django-environ` | `IMPLEMENTED_NOT_FULLY_VERIFIED` (host `talenttrace` role pending) |
| Core API — Remaining 6 Domain Apps | `services/core-api/{students,evidence,competencies,placements,assessments,audit}` | Django app boilerplate | `SCAFFOLDED` (empty models/views/tests) |
| Web Portal | `apps/web` | Next.js 16, React 19, TypeScript, Tailwind CSS v4 | `SCAFFOLDED` (landing page + typed health client) |
| Mobile Companion | `apps/mobile` | Flutter 3.47, Dart 3.13, Riverpod, GoRouter, Dio | `SCAFFOLDED` (theme, router, static overview screen) |
| Agent API | `services/agent-api` | FastAPI 0.165, LangGraph 1.2 | `SCAFFOLDED` (compiled 6-node `StateGraph` returning placeholders; no LLM calls) |
| Assessment Runner | `services/assessment-runner` | Isolated Sandbox Contracts | `DOCUMENTED_NOT_IMPLEMENTED` (architecture & JSON schemas only) |
| Shared Contracts | `packages/contracts` | OpenAPI / Event Schemas | `DOCUMENTED_NOT_IMPLEMENTED` (README placeholder only) |
| Redis & RabbitMQ Infrastructure | Host services | Redis, RabbitMQ | `PLANNED` (env placeholders only) |

## Core Architectural Invariants

1. **Single Authoritative System of Record (Intended & Enforced in Phase 2.1):** Only `services/core-api` connects to the relational database.
2. **Server-Side Tenant Resolution (`IMPLEMENTED_AND_TESTED`):** `tenants.scoping.resolve_verified_membership()` verifies every request against active `InstitutionMembership` records rather than trusting client-supplied tenant IDs.
3. **Advisory-Only AI (`SCAFFOLDED`):** `services/agent-api` enforces `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"` in graph state, though functional AI analysis is `PLANNED`.
4. **Local-First Runtime (No Docker):** Services run natively via dedicated Python `.venv` environments, Node.js, Flutter, and local PostgreSQL 16.

![High-Level System Architecture](../../assets/architecture/system-architecture.svg)
