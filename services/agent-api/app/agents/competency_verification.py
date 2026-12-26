from app.graphs.state import AgentOrchestrationState


def competency_verification_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Cross-check student competencies against industry role benchmarks."""
    benchmarks = state.get("industry_benchmarks", {})
    required = benchmarks.get("normalized_skills", [])
    student_skills = state.get("student_skills", [])

    skill_map = {
        str(item.get("skill_name", "")).strip().lower(): item
        for item in student_skills
        if item.get("skill_name")
    }

    matched: list[str] = []
    verified_matched: list[str] = []
    missing: list[str] = []

    for req in required:
        entry = skill_map.get(req.lower())
        if entry:
            matched.append(req)
            if entry.get("verification_state") == "verified":
                verified_matched.append(req)
        else:
            missing.append(req)

    readiness = int(round((len(matched) / max(len(required), 1)) * 100))

    return {
        "verification_summary": {
            "node": "competency_verification",
            "matched_skills": matched,
            "verified_matched_skills": verified_matched,
            "missing_skills": missing,
            "readiness_score": readiness,
            "advisory_only": True,
        }
    }
