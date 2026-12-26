from app.graphs.state import AgentOrchestrationState


def governance_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Enforce human-in-the-loop approval and policy guardrails on all AI outputs."""
    flags = list(state.get("governance_flags", []))
    evidence_signals = state.get("evidence_signals", {})
    if state.get("workflow_goal") == "analyze_evidence" and not evidence_signals.get("has_source_uri"):
        flags.append("No source repository/document URI attached; manual officer review advised.")

    return {
        "governance_flags": flags,
        "requires_human_approval": True,
        "final_decision_authority": "human_placement_officer",
    }
