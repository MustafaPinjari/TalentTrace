# Responsible AI & Human-in-the-Loop Governance

> **Status:** `SCAFFOLDED` — `services/agent-api/app/agents/governance.py` sets structural state (`requires_human_approval = True`, `final_decision_authority = "human_placement_officer"`) tested in `tests/test_health_and_graph.py`. LLM-based policy checks, bias auditing, calibration evaluations, and persistent audit logging (`audit`) remain `PLANNED`.

## Architectural Guardrails

1. **No Autonomous Final Decisions:** AI agents in `services/agent-api` are designed to be strictly advisory. Neither LangGraph nor any LLM output may directly mark a student eligible, ineligible, or hired.
2. **Inspectable Evidence Provenance (`PLANNED`):** Every future competency verification signal or shortlist score must cite concrete evidence artifacts or assessment outcomes rather than opaque scores.
3. **Human Override First-Class (`PLANNED`):** Placement officers (`tp_officer`) will approve, reject, or override any AI recommendation in `services/core-api`, with mandatory reason capture logged to `audit`.
4. **Governance Node Review (`SCAFFOLDED`):** Every LangGraph orchestration run passes through `app/agents/governance.py` before returning state.
