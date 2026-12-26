# Placement Management Module

> **Status:** `SCAFFOLDED` — `services/core-api/placements/` contains empty Django app boilerplate (`models.py`, `views.py`, `tests.py`), `services/agent-api/app/agents/placement_operations.py` returns a static placeholder dict, and `features/placement(s)/` folders contain `.gitkeep` placeholders. All job drive and approval workflows are `PLANNED`.

![Placement Approval Workflow](../../assets/diagrams/placement-approval-workflow.svg)

## Scope

- Django app: `services/core-api/placements` (`SCAFFOLDED`)
- Agent node: `services/agent-api/app/agents/placement_operations.py` (`SCAFFOLDED`)
- Web / Mobile folders: `features/placement` / `features/placements` (`SCAFFOLDED`)

## Governance Rule

`services/agent-api` may rank candidate fit and explain evidence alignment, **but final student eligibility and placement decisions are strictly executed by authorized human placement officers** (`tp_officer`) in `services/core-api`.
