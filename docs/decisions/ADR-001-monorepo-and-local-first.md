# ADR-001: Monorepo Layout, Native Local Runtime, and Human-Approved Placement Governance

- **Status:** Accepted
- **Date:** 2026-12-02
- **Deciders:** Team Chaos (Quasar 5.0 – PS03)

## Context

TalentTrace spans web (`apps/web`), mobile (`apps/mobile`), system-of-record backend (`services/core-api`), multi-agent AI orchestration (`services/agent-api`), and a future isolated assessment runner (`services/assessment-runner`).

## Decisions

1. **Single Monorepo:** Keep clients, services, contracts, architecture docs, and diagrams synchronized in one Git repository.
2. **Official CLI Initialization:** Initialize Next.js, Flutter, and Django using official framework generators rather than hand-crafted boilerplate.
3. **No Docker / Kubernetes in Baseline:** Run each service natively using separate Python virtual environments and locally installed PostgreSQL.
4. **Coordinated LangGraph Orchestration:** Model the six logical agents as specialized graph nodes within one compiled LangGraph `StateGraph` rather than six independent LLM apps.
5. **Mandatory Human Approval:** Agents never finalize student eligibility or placement decisions; `services/core-api` enforces human officer sign-off and audit logging.
