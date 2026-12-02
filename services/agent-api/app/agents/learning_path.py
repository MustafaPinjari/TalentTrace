from app.graphs.state import AgentOrchestrationState


def learning_path_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Synthesize targeted upskilling milestones from verified skill gaps."""
    return {
        "learning_path": state.get("learning_path", []),
    }
