# Placement Management Module

> **Status:** Django `placements` app, LangGraph `placement_operations` node, and `features/placement` are **In progress** (scaffolded); drive workflows are **Planned**.

![Placement Approval Workflow](../../assets/diagrams/placement-approval-workflow.svg)

## Scope

- Django app: `services/core-api/placements`
- Agent node: `services/agent-api/app/agents/placement_operations.py`
- Web / Mobile folders: `features/placement` / `features/placements`

## Governance Rule

`services/agent-api` may rank candidate fit and explain evidence alignment, **but final student eligibility and placement decisions are strictly executed by authorized human placement officers** in `services/core-api`.
