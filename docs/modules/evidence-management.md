# Evidence Management Module

> **Status:** Django `evidence` app and LangGraph `evidence_intelligence` node are **In progress** (scaffolded); ingestion pipelines are **Planned**.

![Evidence Verification Lifecycle](../../assets/diagrams/evidence-verification-lifecycle.svg)

## Scope

- Django app: `services/core-api/evidence`
- Agent node: `services/agent-api/app/agents/evidence_intelligence.py`
- Web / Mobile folders: `features/evidence`

## Planned Capabilities

- Register project repositories, demo URLs, internship letters, and technical certificates.
- Compute deterministic SHA-256 content fingerprints at submission time.
- Track artifact lifecycle states (`submitted`, `analyzing`, `challenged`, `reviewable`, `verified`, `flagged`).
