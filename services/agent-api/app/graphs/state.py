from typing import Any, TypedDict


class AgentOrchestrationState(TypedDict, total=False):
    """Shared LangGraph state coordinated across all specialized agent nodes."""

    tenant_id: str
    student_id: str
    workflow_goal: str
    evidence_signals: dict[str, Any]
    industry_benchmarks: dict[str, Any]
    verification_summary: dict[str, Any]
    learning_path: list[dict[str, Any]]
    advisory_shortlist: dict[str, Any]
    governance_flags: list[str]
    requires_human_approval: bool
    final_decision_authority: str
