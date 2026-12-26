from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents import (
    competency_verification_node,
    evidence_intelligence_node,
    governance_node,
    industry_intelligence_node,
    learning_path_node,
    placement_operations_node,
    skill_gap_analysis_node,
)
from app.graphs.state import AgentOrchestrationState

AGENT_NODE_NAMES = [
    "evidence_intelligence",
    "competency_verification",
    "industry_intelligence",
    "skill_gap_analysis",
    "learning_path",
    "placement_operations",
    "governance",
]


def _route_from_start(state: AgentOrchestrationState) -> str:
    goal = state.get("workflow_goal", "full_pipeline")
    if goal == "analyze_job":
        return "industry_intelligence"
    if goal == "skill_gap":
        return "industry_intelligence"
    if goal == "advisory_shortlist":
        return "skill_gap_analysis"
    return "evidence_intelligence"


def _route_after_competency(state: AgentOrchestrationState) -> str:
    if state.get("workflow_goal") == "analyze_evidence":
        return "governance"
    return "industry_intelligence"


def _route_after_industry(state: AgentOrchestrationState) -> str:
    if state.get("workflow_goal") == "analyze_job":
        return "governance"
    return "skill_gap_analysis"


def _route_after_skill_gap(state: AgentOrchestrationState) -> str:
    if state.get("workflow_goal") == "advisory_shortlist":
        return "placement_operations"
    return "learning_path"


def _route_after_learning(state: AgentOrchestrationState) -> str:
    if state.get("workflow_goal") == "skill_gap":
        return "governance"
    return "placement_operations"


def build_workflow() -> StateGraph:
    """Build conditional-routing LangGraph workflow across all 7 specialized agents."""
    workflow = StateGraph(AgentOrchestrationState)

    workflow.add_node("evidence_intelligence", evidence_intelligence_node)
    workflow.add_node("competency_verification", competency_verification_node)
    workflow.add_node("industry_intelligence", industry_intelligence_node)
    workflow.add_node("skill_gap_analysis", skill_gap_analysis_node)
    workflow.add_node("learning_path", learning_path_node)
    workflow.add_node("placement_operations", placement_operations_node)
    workflow.add_node("governance", governance_node)

    workflow.add_conditional_edges(
        START,
        _route_from_start,
        {
            "evidence_intelligence": "evidence_intelligence",
            "industry_intelligence": "industry_intelligence",
            "skill_gap_analysis": "skill_gap_analysis",
        },
    )
    workflow.add_edge("evidence_intelligence", "competency_verification")
    workflow.add_conditional_edges(
        "competency_verification",
        _route_after_competency,
        {
            "governance": "governance",
            "industry_intelligence": "industry_intelligence",
        },
    )
    workflow.add_conditional_edges(
        "industry_intelligence",
        _route_after_industry,
        {
            "governance": "governance",
            "skill_gap_analysis": "skill_gap_analysis",
        },
    )
    workflow.add_conditional_edges(
        "skill_gap_analysis",
        _route_after_skill_gap,
        {
            "learning_path": "learning_path",
            "placement_operations": "placement_operations",
        },
    )
    workflow.add_conditional_edges(
        "learning_path",
        _route_after_learning,
        {
            "governance": "governance",
            "placement_operations": "placement_operations",
        },
    )
    workflow.add_edge("placement_operations", "governance")
    workflow.add_edge("governance", END)

    return workflow


def build_orchestrator_graph(with_checkpointer: bool = False):
    workflow = build_workflow()
    if with_checkpointer:
        return workflow.compile(checkpointer=MemorySaver())
    return workflow.compile()


orchestrator_graph = build_orchestrator_graph(with_checkpointer=False)
checkpointed_orchestrator_graph = build_orchestrator_graph(with_checkpointer=True)
