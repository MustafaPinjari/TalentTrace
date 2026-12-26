# Audit & Governance Module

> **Status:** `SCAFFOLDED` — `services/core-api/audit/` contains empty Django app boilerplate (`models.py`, `views.py`, `tests.py`), `services/agent-api/app/agents/governance.py` sets static `requires_human_approval=True` state, and `apps/web/src/features/administration/` contains `.gitkeep` only. **No `AuditEvent` model, append-only ledger, or cryptographic hash-chaining is implemented (`PLANNED`).**

## Scope

- Django app: `services/core-api/audit` (`SCAFFOLDED`)
- Agent node: `services/agent-api/app/agents/governance.py` (`SCAFFOLDED`)
- Web folder: `apps/web/src/features/administration` (`SCAFFOLDED`)

## Planned Capabilities (`PLANNED`)

- Append-only event ledger recording evidence verifications, AI advisory summaries, human eligibility approvals, and administrative overrides.
- Cryptographic hash chaining (`prev_event_hash` → `event_hash`) to detect retrospective tampering.
- Exportable governance audit views for institutional compliance reviews.
