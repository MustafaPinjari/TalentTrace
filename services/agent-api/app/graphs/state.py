from typing import Any, TypedDict


class AgentOrchestrationState(TypedDict, total=False):
    """Shared LangGraph state coordinated across all specialized agent nodes."""

    tenant_id: str
    student_id: str
    workflow_goal: str

    # Evidence analysis inputs
    evidence_title: str
    evidence_kind: str
    evidence_url: str
    evidence_summary: str
    claimed_skills: list[str]

    # Skill-gap & shortlist inputs
    target_role: str
    required_skills: list[str]
    student_skills: list[dict[str, Any]]
    min_cgpa: float
    student_cgpa: float

    # Node outputs
    evidence_signals: dict[str, Any]
    industry_benchmarks: dict[str, Any]
    verification_summary: dict[str, Any]
    learning_path: list[dict[str, Any]]
    advisory_shortlist: dict[str, Any]
    governance_flags: list[str]
    requires_human_approval: bool
    final_decision_authority: str
