from app.graphs.state import AgentOrchestrationState


def placement_operations_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Prepare advisory drive-fit rankings without making final eligibility decisions."""
    return {
        "advisory_shortlist": {
            "status": "scaffolded",
            "node": "placement_operations",
            "advisory_only": True,
        }
    }
