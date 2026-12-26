from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import CompetencyVerificationOutput


def competency_verification_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Agent 2: Compares claimed vs demonstrated signals; never bypasses human review."""
    signals = state.get("evidence_signals", {})
    detected = list(signals.get("detected_signals", []))
    claimed = [s.strip() for s in state.get("claimed_skills", []) if s.strip()]
    student_skills = list(state.get("student_skills", []))
    required = list(state.get("required_skills", []))

    detected_lower = {s.lower() for s in detected}
    contradictions: list[str] = []
    for c in claimed:
        if c.lower() not in detected_lower and not signals.get("has_source_uri"):
            contradictions.append(
                f"Claimed skill '{c}' lacks corroborating source URI or narrative signal."
            )

    advisory_confidence = int(signals.get("suggested_confidence", 50))
    if contradictions:
        advisory_confidence = max(25, advisory_confidence - 10)

    inferred_level = (
        "advanced"
        if advisory_confidence >= 80
        else "intermediate"
        if advisory_confidence >= 55
        else "beginner"
    )

    # Also compute competency vs required alignment when skills/requirements exist
    verified_set = {
        s["skill_name"].lower()
        for s in student_skills
        if s.get("verification_state") in ("verified", "assessed")
    }
    matched = [r for r in required if r.lower() in verified_set]
    missing = [r for r in required if r.lower() not in verified_set]
    readiness = int((len(matched) / max(len(required), 1)) * 100) if required else 0

    output = CompetencyVerificationOutput(
        matched_taxonomy_skills=detected,
        contradictions=contradictions,
        inferred_level=inferred_level,
        advisory_confidence=advisory_confidence,
        human_review_required=True,
        matched_skills=matched,
        missing_skills=missing,
        readiness_score=readiness,
    )

    trace = list(state.get("execution_trace", []))
    trace.append("competency_verification")
    return {
        "verification_summary": output.model_dump(),
        "execution_trace": trace,
    }
