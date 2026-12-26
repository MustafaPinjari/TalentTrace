from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import SkillGapDetailOutput, SkillGapOutput


def skill_gap_analysis_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Agent 4: Compares verified skills vs benchmarks with explainable gap diagnostics."""
    target_role = state.get("target_role") or "Backend Engineer"
    required = list(state.get("required_skills", []))
    if not required:
        required = list(
            state.get("industry_benchmarks", {}).get("extracted_skills", [])
        ) or ["Python", "Django", "PostgreSQL", "System Design", "Testing"]

    student_skills = list(state.get("student_skills", []))
    verified_names = {
        s["skill_name"].lower()
        for s in student_skills
        if s.get("verification_state") in ("verified", "assessed")
    }
    claimed_only_names = {
        s["skill_name"].lower()
        for s in student_skills
        if s.get("verification_state") in ("claimed", "ai_inferred")
    }

    matched = [r for r in required if r.lower() in verified_names]
    missing = [r for r in required if r.lower() not in verified_names]
    unverified_claimed = [r for r in missing if r.lower() in claimed_only_names]
    readiness = int((len(matched) / max(len(required), 1)) * 100)

    gap_details: list[SkillGapDetailOutput] = []
    for idx, skill in enumerate(missing):
        is_claimed = skill.lower() in claimed_only_names
        gap_details.append(
            SkillGapDetailOutput(
                skill=skill,
                priority="critical" if idx < 3 else "recommended",
                what_is_missing=(
                    f"{skill} is self-claimed but not yet human-verified."
                    if is_claimed
                    else f"No verified competency or evidence artifact recorded for {skill}."
                ),
                why_it_matters=f"{skill} is a core benchmark requirement for {target_role}.",
                what_to_do=(
                    f"Submit a repository link or complete the practical {skill} assessment for T&P review."
                    if is_claimed
                    else f"Build a focused {skill} artifact and complete an institution practical assessment."
                ),
                demonstrating_evidence=f"Verified code repository + passing practical assessment in {skill}.",
            )
        )

    output = SkillGapOutput(
        target_role=target_role,
        matched_skills=matched,
        missing_skills=missing,
        unverified_claimed_skills=unverified_claimed,
        readiness_score=readiness,
        gap_details=gap_details,
    )

    trace = list(state.get("execution_trace", []))
    trace.append("skill_gap_analysis")
    return {
        "skill_gap_summary": output.model_dump(),
        "execution_trace": trace,
    }
