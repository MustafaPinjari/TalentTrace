from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import LearningMilestoneOutput


def learning_path_node(state: AgentOrchestrationState) -> AgentOrchestrationState:
    """Agent 5: Builds personalized learning milestones aligned to verified skill gaps."""
    gap_summary = state.get("skill_gap_summary", {})
    gap_details = list(gap_summary.get("gap_details", []))
    missing = list(gap_summary.get("missing_skills", []))
    target_role = state.get("target_role") or "Target Engineering Role"

    milestones: list[dict] = []
    if gap_details:
        for item in gap_details:
            skill = item["skill"]
            milestones.append(
                LearningMilestoneOutput(
                    skill=skill,
                    priority=item.get("priority", "critical"),
                    milestone=item.get("what_to_do", f"Demonstrate {skill}."),
                    recommended_project=f"Build a tested service component using {skill} with README architecture notes.",
                    recommended_assessment=f"Complete institution {skill} Practical Verification Check.",
                    suggested_check=item.get("demonstrating_evidence", "Officer-verified artifact"),
                ).model_dump()
            )
    else:
        for skill in missing:
            milestones.append(
                LearningMilestoneOutput(
                    skill=skill,
                    priority="critical",
                    milestone=f"Demonstrate verified competency in {skill} for {target_role}.",
                    recommended_project=f"Publish documented {skill} project.",
                    recommended_assessment=f"Pass {skill} practical check.",
                    suggested_check="Submit repository + assessment.",
                ).model_dump()
            )

    trace = list(state.get("execution_trace", []))
    trace.append("learning_path")
    return {
        "learning_path": milestones,
        "execution_trace": trace,
    }
