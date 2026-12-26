# Service Boundaries

> **Status:** Enforced in repository structure. `services/core-api` (`accounts` and `tenants`) is `IMPLEMENTED_AND_TESTED` (SQLite test DB); the remaining 6 Django apps, `apps/web`, `apps/mobile` (Flutter), and `services/agent-api` are `SCAFFOLDED`; `services/assessment-runner` is `DOCUMENTED_NOT_IMPLEMENTED`.

![Service Boundaries](../../assets/architecture/service-boundaries.svg)

## Ownership Rules

### 1. `services/core-api` (System of Record)
- **Currently Owns (`IMPLEMENTED_AND_TESTED`):** Email-first authentication, session auth, multi-tenant institutions, memberships, invitations, RBAC permissions, and server-side tenant scoping.
- **Will Own (`SCAFFOLDED` / `PLANNED`):** Student profiles, evidence metadata, competency states, placement drives, human approvals, and the append-only audit log.
- **Never Does:** Direct LLM prompt management or untrusted candidate code execution.

### 2. `services/agent-api` (Advisory Intelligence — `SCAFFOLDED`)
- **Currently Owns:** Compiled six-node LangGraph `StateGraph` topology, `/health`, and `/api/v1/orchestration/graph`.
- **Will Own (`PLANNED`):** Prompt templates, tool invocations, skill-gap computation, learning-path synthesis, and governance checks.
- **Never Does:** Direct writes to PostgreSQL or autonomous final student eligibility changes.

### 3. `services/assessment-runner` (Isolated Execution — `DOCUMENTED_NOT_IMPLEMENTED`)
- **Will Own (`PLANNED`):** Deterministic, resource-capped, network-disabled execution of candidate practical submissions.
- **Never Does:** Holds database credentials, LLM API keys, or cross-tenant storage access.

### 4. `apps/web` & `apps/mobile` (Presentation Layer — `SCAFFOLDED`)
- **Currently Owns:** Next.js landing page + typed health client (`apps/web`), Flutter overview shell + Riverpod/Dio/GoRouter wiring (`apps/mobile`).
- **Never Does:** Client-side trust decisions, direct database access, or unapproved placement mutations.
