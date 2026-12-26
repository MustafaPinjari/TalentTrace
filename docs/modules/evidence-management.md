# Evidence Management Module

> **Status:** `SCAFFOLDED` — `services/core-api/evidence/` contains empty Django app boilerplate (`models.py`, `views.py`, `tests.py`), `services/agent-api/app/agents/evidence_intelligence.py` returns a static placeholder dict, and `features/evidence/` folders contain `.gitkeep` placeholders. All ingestion and verification workflows are `PLANNED`.

![Evidence Verification Lifecycle](../../assets/diagrams/evidence-verification-lifecycle.svg)

## Scope

- Django app: `services/core-api/evidence` (`SCAFFOLDED`)
- Agent node: `services/agent-api/app/agents/evidence_intelligence.py` (`SCAFFOLDED`)
- Web / Mobile folders: `features/evidence` (`SCAFFOLDED`)

## Planned Capabilities (`PLANNED`)

- Register project repositories, demo URLs, internship letters, and technical certificates scoped by `institution`.
- Compute deterministic SHA-256 content fingerprints at submission time.
- Track artifact lifecycle states (`submitted`, `analyzing`, `challenged`, `reviewable`, `verified`, `flagged`).
