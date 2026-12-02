# Agentic Workflow Architecture

> **Status:** LangGraph `StateGraph` topology and six node modules are **Implemented** as an executable scaffold in `services/agent-api`; LLM-backed domain logic is **Planned**.

![Multi-Agent Architecture](../../assets/architecture/multi-agent-architecture.svg)

## Single Orchestrated Graph Design

TalentTrace intentionally avoids creating six separate LLM applications. Instead, `services/agent-api/app/graphs/orchestrator.py` compiles a single LangGraph `StateGraph` over a shared `AgentOrchestrationState` (`app/graphs/state.py`):

1. **Evidence Intelligence Node (`evidence_intelligence`):** Parses submitted repositories, documentation, and certificates to extract concrete skill indicators.
2. **Industry Intelligence Node (`industry_intelligence`):** Normalizes recruiter job descriptions and industry competency benchmarks.
3. **Competency Verification Node (`competency_verification`):** Compares student skill claims against extracted evidence and practical assessment outcomes.
4. **Learning Path Node (`learning_path`):** Produces prioritized upskilling milestones for identified skill gaps.
5. **Placement Operations Node (`placement_operations`):** Computes advisory drive-fit rankings and human-readable explanations.
6. **Governance Node (`governance`):** Audits outputs for policy/bias flags and sets `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"`.

## Non-Negotiable Decision Guardrail

No agent node is permitted to finalize student eligibility or placement outcomes. All outputs are returned to `services/core-api` as advisory recommendations awaiting explicit human review.
