from app.graphs.state import AgentOrchestrationState


def learning_path_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Synthesize targeted upskilling milestones from verified skill gaps."""
    verification = state.get("verification_summary", {})
    missing = verification.get("missing_skills", [])

    milestones = [
        {
            "skill": skill,
            "milestone": f"Build and document a reproducible artifact demonstrating {skill}",
            "suggested_check": "Link code repository and complete practical assessment",
        }
        for skill in missing
    ]
    return {"learning_path": milestones}
