# C4 Context Diagram

> **Status:** `DOCUMENTED_NOT_IMPLEMENTED` / `PLANNED` for external integrations (`GitHub / GitLab` and `LLM Inference Provider`); core client and service boundaries are `SCAFFOLDED` with Phase 2.1 identity/multi-tenancy `IMPLEMENTED_AND_TESTED` in `services/core-api`.

## System Context

TalentTrace sits at the center of four primary human actor groups and planned external evidence/provider integrations within an educational institution's placement ecosystem.

```mermaid
flowchart LR
  Student["Student<br/>Submits projects, tracks skill gaps, completes assessments (PLANNED)"]
  Officer["Placement Officer / Faculty<br/>Reviews verified traces &amp; approves eligibility (PLANNED)"]
  Recruiter["Recruiter<br/>Publishes role benchmarks &amp; reviews approved cohorts (PLANNED)"]
  Admin["Institution Admin<br/>Manages tenant memberships (IMPLEMENTED_AND_TESTED) &amp; policies"]

  TalentTrace["TalentTrace Platform<br/>(Web &amp; Mobile: SCAFFOLDED · Core API: accounts/tenants IMPLEMENTED_AND_TESTED · Agent API: SCAFFOLDED)"]

  Git["External Code Hosts<br/>(GitHub / GitLab — PLANNED)"]
  LLM["LLM Inference Provider<br/>(Configured via env — PLANNED)"]

  Student --> TalentTrace
  Officer --> TalentTrace
  Recruiter --> TalentTrace
  Admin --> TalentTrace
  TalentTrace -. "Fetches repo metadata (PLANNED)" .-> Git
  TalentTrace -. "Structured reasoning calls (PLANNED)" .-> LLM
```

## External Boundaries

- **Human Actors** interact through `apps/web` (`SCAFFOLDED`) or `apps/mobile` (Flutter, `SCAFFOLDED`) or Core API endpoints (`accounts` & `tenants`: `IMPLEMENTED_AND_TESTED` via Django session auth).
- **External Code Hosts (`PLANNED`):** Read-only metadata/repository inspection for evidence verification.
- **LLM Providers (`PLANNED`):** Accessed solely by `services/agent-api` with minimized PII.
