# Audit & Governance Module

> **Status:** Django `audit` app and LangGraph `governance` node are **In progress** (scaffolded); hash-chained ledger persistence is **Planned**.

## Scope

- Django app: `services/core-api/audit`
- Agent node: `services/agent-api/app/agents/governance.py`
- Web folder: `apps/web/src/features/administration`

## Planned Capabilities

- Append-only event ledger recording evidence verifications, AI advisory summaries, human eligibility approvals, and administrative overrides.
- Cryptographic hash chaining (`prev_event_hash` → `event_hash`) to detect retrospective tampering.
- Exportable governance audit views for institutional compliance reviews.
