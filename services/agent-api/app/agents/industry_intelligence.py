from app.graphs.state import AgentOrchestrationState


def industry_intelligence_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Normalize role skill expectations and industry competency benchmarks."""
    required = [s.strip() for s in state.get("required_skills", []) if s.strip()]
    if not required:
        required = ["Python", "Django", "PostgreSQL", "System Design", "Testing"]

    return {
        "industry_benchmarks": {
            "node": "industry_intelligence",
            "target_role": state.get("target_role") or "Backend Software Engineer",
            "normalized_skills": required,
            "min_cgpa": float(state.get("min_cgpa", 0.0)),
        }
    }
