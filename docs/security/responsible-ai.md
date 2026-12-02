# Responsible AI & Human-in-the-Loop Governance

> **Status:** Structural guardrail (`requires_human_approval = True`, `final_decision_authority = "human_placement_officer"`) **Implemented** in `services/agent-api`; bias auditing and calibration evaluations are **Planned**.

## Architectural Guardrails

1. **No Autonomous Final Decisions:** AI agents in `services/agent-api` are strictly advisory. Neither LangGraph nor any LLM output may directly mark a student eligible, ineligible, or hired.
2. **Inspectable Evidence Provenance:** Every competency verification signal or shortlist score must cite concrete evidence artifacts or assessment outcomes rather than opaque scores.
3. **Human Override First-Class:** Placement officers can approve, reject, or override any AI recommendation, with mandatory reason capture logged to `audit`.
4. **Governance Node Review:** Every LangGraph orchestration run passes through `app/agents/governance.py` before returning results to `core-api`.
