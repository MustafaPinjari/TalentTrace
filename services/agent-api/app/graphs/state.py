from typing import Any, TypedDict


class AgentOrchestrationState(TypedDict, total=False):
    """Shared LangGraph state coordinated across all 7 specialized agent nodes."""

    tenant_id: str
    student_id: str
    workflow_goal: str

    # Evidence analysis inputs
    evidence_title: str
    evidence_kind: str
    evidence_url: str
    evidence_summary: str
    claimed_skills: list[str]

    # Industry / Job Intelligence inputs
    job_description: str
    target_role: str
    required_skills: list[str]

    # Student skills & placement inputs
    student_skills: list[dict[str, Any]]
    min_cgpa: float
    student_cgpa: float

    # Structured node outputs
    evidence_signals: dict[str, Any]
    industry_benchmarks: dict[str, Any]
    verification_summary: dict[str, Any]
    skill_gap_summary: dict[str, Any]
    learning_path: list[dict[str, Any]]
    advisory_shortlist: dict[str, Any]
    governance_flags: list[str]
    execution_trace: list[str]
    inference_mode: str
    requires_human_approval: bool
    final_decision_authority: str
