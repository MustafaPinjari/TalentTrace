# Service Boundaries

> **Status:** Enforced in repository layout; inter-service business endpoints are **Planned**.

![Service Boundaries](../../assets/architecture/service-boundaries.svg)

## Ownership Rules

### 1. `services/core-api` (System of Record)
- **Owns:** Authentication, multi-tenant isolation, student profiles, evidence metadata, competency states, placement drives, human approvals, and the append-only audit log.
- **Never Does:** Direct LLM prompt management or untrusted candidate code execution.

### 2. `services/agent-api` (Advisory Intelligence)
- **Owns:** LangGraph state orchestration, prompt templates, tool invocations, skill-gap computation, learning-path synthesis, and governance verification checks.
- **Never Does:** Direct writes to the PostgreSQL database or autonomous final student eligibility changes.

### 3. `services/assessment-runner` (Proposed Isolated Execution)
- **Will Own:** Deterministic, resource-capped, network-disabled execution of candidate practical submissions.
- **Never Does:** Holds database credentials, LLM API keys, or cross-tenant storage access.

### 4. `apps/web` & `apps/mobile` (Presentation Layer)
- **Owns:** UI rendering, local view state, accessibility, and typed API client calls configured via environment variables.
- **Never Does:** Client-side trust decisions, direct database access, or unapproved placement mutations.
