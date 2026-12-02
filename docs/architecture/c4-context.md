# C4 Context Diagram

> **Status:** Proposed architecture & initialized system boundaries

## System Context

TalentTrace sits at the center of four primary human actor groups and external evidence/provider integrations within an educational institution's placement ecosystem.

```mermaid
flowchart LR
  Student["Student<br/>Submits projects, tracks skill gaps, completes assessments"]
  Officer["Placement Officer / Faculty<br/>Reviews verified traces &amp; approves eligibility"]
  Recruiter["Recruiter<br/>Publishes role benchmarks &amp; reviews approved cohorts"]
  Admin["Institution Admin<br/>Manages tenant policies, RBAC &amp; audit trails"]

  TalentTrace["TalentTrace Platform<br/>(Web, Mobile, Core API, Agent API, Planned Runner)"]

  Git["External Code Hosts<br/>(GitHub / GitLab — Planned)"]
  LLM["LLM Inference Provider<br/>(Configured via env — Planned)"]

  Student --> TalentTrace
  Officer --> TalentTrace
  Recruiter --> TalentTrace
  Admin --> TalentTrace
  TalentTrace -. "Fetches repo metadata (Planned)" .-> Git
  TalentTrace -. "Structured reasoning calls (Planned)" .-> LLM
```

## External Boundaries

- **Human Actors** interact exclusively through `apps/web` or `apps/mobile` over HTTPS.
- **External Code Hosts (Planned):** Read-only metadata/repository inspection for evidence verification.
- **LLM Providers (Planned):** Accessed solely by `services/agent-api` with minimized PII.
