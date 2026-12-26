from app.graphs.state import AgentOrchestrationState


def placement_operations_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Prepare advisory drive-fit rankings without making final eligibility decisions."""
    benchmarks = state.get("industry_benchmarks", {})
    verification = state.get("verification_summary", {})

    required = benchmarks.get("normalized_skills", [])
    verified_matched = verification.get("verified_matched_skills", [])
    min_cgpa = float(benchmarks.get("min_cgpa", 0.0))
    student_cgpa = float(state.get("student_cgpa", 0.0))

    skill_score = (len(verified_matched) / max(len(required), 1)) * 80
    cgpa_meets = student_cgpa >= min_cgpa
    cgpa_bonus = 20 if cgpa_meets else 5
    advisory_score = min(100, int(round(skill_score + cgpa_bonus)))

    return {
        "advisory_shortlist": {
            "node": "placement_operations",
            "advisory_score": advisory_score,
            "matched_verified_skills": verified_matched,
            "cgpa_meets_threshold": cgpa_meets,
            "advisory_only": True,
        }
    }
