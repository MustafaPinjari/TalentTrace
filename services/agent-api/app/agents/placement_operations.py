from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import PlacementShortlistOutput


def placement_operations_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Agent 6: Generates explainable advisory candidate scores; never approves hiring."""
    required = list(state.get("required_skills", []))
    student_skills = list(state.get("student_skills", []))
    min_cgpa = float(state.get("min_cgpa", 0.0) or 0.0)
    student_cgpa = float(state.get("student_cgpa", 0.0) or 0.0)

    verified_map = {
        s["skill_name"].lower(): int(s.get("confidence_score", 0))
        for s in student_skills
        if s.get("verification_state") in ("verified", "assessed")
    }
    matched = [r for r in required if r.lower() in verified_map]
    missing = [r for r in required if r.lower() not in verified_map]
    skill_pct = (len(matched) / max(len(required), 1)) * 80 if required else 60
    cgpa_meets = student_cgpa >= min_cgpa
    cgpa_bonus = 20 if cgpa_meets else 5
    advisory_score = min(100, int(round(skill_pct + cgpa_bonus)))

    output = PlacementShortlistOutput(
        advisory_score=advisory_score,
        matched_verified_skills=matched,
        missing_evidence=[f"Missing verified proof for {m}" for m in missing],
        cgpa_meets_threshold=cgpa_meets,
        explanation=(
            f"Matched {len(matched)}/{max(len(required), 1)} verified skill(s); "
            f"CGPA {'meets' if cgpa_meets else 'is below'} minimum threshold ({min_cgpa})."
        ),
        requires_human_approval=True,
        final_decision_authority="human_placement_officer",
    )

    trace = list(state.get("execution_trace", []))
    trace.append("placement_operations")
    return {
        "advisory_shortlist": output.model_dump(),
        "execution_trace": trace,
    }
