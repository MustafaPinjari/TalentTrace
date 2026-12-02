from langgraph.graph import END, START, StateGraph

from app.agents import (
    competency_verification_node,
    evidence_intelligence_node,
    governance_node,
    industry_intelligence_node,
    learning_path_node,
    placement_operations_node,
)
from app.graphs.state import AgentOrchestrationState

AGENT_NODE_NAMES = [
    "evidence_intelligence",
    "industry_intelligence",
    "competency_verification",
    "learning_path",
    "placement_operations",
    "governance",
]


def build_orchestrator_graph():
    """Compile the coordinated LangGraph workflow for TalentTrace intelligence."""
    workflow = StateGraph(AgentOrchestrationState)

    workflow.add_node("evidence_intelligence", evidence_intelligence_node)
    workflow.add_node("industry_intelligence", industry_intelligence_node)
    workflow.add_node("competency_verification", competency_verification_node)
    workflow.add_node("learning_path", learning_path_node)
    workflow.add_node("placement_operations", placement_operations_node)
    workflow.add_node("governance", governance_node)

    workflow.add_edge(START, "evidence_intelligence")
    workflow.add_edge("evidence_intelligence", "industry_intelligence")
    workflow.add_edge("industry_intelligence", "competency_verification")
    workflow.add_edge("competency_verification", "learning_path")
    workflow.add_edge("learning_path", "placement_operations")
    workflow.add_edge("placement_operations", "governance")
    workflow.add_edge("governance", END)

    return workflow.compile()


orchestrator_graph = build_orchestrator_graph()
