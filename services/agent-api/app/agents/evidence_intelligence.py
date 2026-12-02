from app.graphs.state import AgentOrchestrationState


def evidence_intelligence_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Extract structured skill signals from submitted project & certificate artifacts."""
    return {
        "evidence_signals": {
            "status": "scaffolded",
            "node": "evidence_intelligence",
        }
    }
