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

**Current Implementation Reality:** Phases 2.1–2.3 and Phases 3A–3D are implemented across `services/core-api` (including custom users, multi-tenant PostgreSQL 16 FORCE RLS & composite FKs, students, evidence revisions, competency verification lifecycle, randomized question-bank assessments, interviews, offers, reports CSV/XLSX, notifications, GitHub OAuth boundary, and durable `ops` background queue), `services/agent-api`, `services/assessment-runner`, `apps/web`, and `apps/mobile`. External integrations without local credentials or runtimes (Docker daemon for live code sandbox execution, live `LLM_API_KEY`, Redis server, GitHub OAuth secrets, SMTP server) remain cleanly guarded behind explicit boundaries.

| Component | Path | Technology | Status |
|---|---|---|---|
| Core API — Domain & Multi-Tenancy (`accounts`, `tenants`, `students`, `evidence`, `competencies`, `assessments`, `placements`, `audit`, `integrations`, `notifications`, `ops`) | `services/core-api` | Django 6.1, DRF 3.18, `drf-spectacular`, PostgreSQL 16 `FORCE RLS` | `IMPLEMENTED_AND_TESTED` (PostgreSQL 16 & SQLite suites) |
| Web Portal (4 Role Workspaces & Landing) | `apps/web` | Next.js 16, React 19, TypeScript, Tailwind CSS v4 | `IMPLEMENTED_AND_TESTED` (`lint`, `build`, Playwright E2E) |
| Mobile Companion (Student & Role Dashboards) | `apps/mobile` | Flutter 3.47, Dart 3.13, Riverpod, GoRouter, Dio | `IMPLEMENTED_AND_TESTED` (`flutter analyze` & widget tests) |
| Agent API (Orchestration, Question Gen, Code Defense) | `services/agent-api` | FastAPI 0.165, LangGraph 1.2 | `IMPLEMENTED_AND_TESTED` (defaults to `deterministic_dev_adapter` without `LLM_API_KEY`) |
| Assessment Runner (HMAC Sandbox & AST Plagiarism) | `services/assessment-runner` | FastAPI, HMAC-SHA256, Docker Hardened CLI, Python AST | `IMPLEMENTED_NOT_FULLY_VERIFIED` (unit-tested contracts & AST; live container execution requires host Docker) |
| Shared Contracts | `packages/contracts` | JSON Schemas (`assessment-job`, `assessment-result`) | `IMPLEMENTED_AND_TESTED` |
| Redis / SMTP / GitHub OAuth | Host / External Providers | TCP RESP Redis adapter, Django SMTP, GitHub OAuth | `BLOCKED_BY_EXTERNAL_DEPENDENCY` unless env credentials/broker are provided |

## Core Architectural Invariants

1. **Single Authoritative System of Record (Intended & Enforced in Phase 2.1):** Only `services/core-api` connects to the relational database.
2. **Server-Side Tenant Resolution (`IMPLEMENTED_AND_TESTED`):** `tenants.scoping.resolve_verified_membership()` verifies every request against active `InstitutionMembership` records rather than trusting client-supplied tenant IDs.
3. **Advisory-Only AI (`SCAFFOLDED`):** `services/agent-api` enforces `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"` in graph state, though functional AI analysis is `PLANNED`.
4. **Local-First Runtime (No Docker):** Services run natively via dedicated Python `.venv` environments, Node.js, Flutter, and local PostgreSQL 16.

![High-Level System Architecture](../../assets/architecture/system-architecture.svg)
