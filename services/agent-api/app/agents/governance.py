from app.graphs.state import AgentOrchestrationState


def governance_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Agent 7: Validates authorization context, provenance, and enforces human authority."""
    flags = list(state.get("governance_flags", []))
    if not state.get("tenant_id"):
        flags.append("Missing tenant_id context in orchestration request.")

    evidence_signals = state.get("evidence_signals", {})
    if state.get("workflow_goal") == "analyze_evidence" and not evidence_signals.get("has_source_uri"):
        flags.append("No source repository/document URI attached; manual officer review advised.")

    verification_summary = state.get("verification_summary", {})
    for contradiction in verification_summary.get("contradictions", []):
        flags.append(contradiction)

    trace = list(state.get("execution_trace", []))
    trace.append("governance")
    return {
        "governance_flags": flags,
        "execution_trace": trace,
        "inference_mode": state.get("inference_mode") or "deterministic_dev_adapter",
        "requires_human_approval": True,
        "final_decision_authority": "human_placement_officer",
    }
