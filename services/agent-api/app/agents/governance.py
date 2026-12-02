from app.graphs.state import AgentOrchestrationState


def governance_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Enforce human-in-the-loop approval and policy guardrails on all AI outputs."""
    flags = list(state.get("governance_flags", []))
    return {
        "governance_flags": flags,
        "requires_human_approval": True,
        "final_decision_authority": "human_placement_officer",
    }
