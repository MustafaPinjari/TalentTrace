from fastapi import APIRouter

from app.graphs.orchestrator import AGENT_NODE_NAMES
from app.schemas.health import GraphMetadataResponse, HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="agent-api", orchestrator_ready=True)


@router.get(
    "/api/v1/orchestration/graph",
    response_model=GraphMetadataResponse,
    tags=["Orchestration"],
)
def get_orchestration_graph() -> GraphMetadataResponse:
    return GraphMetadataResponse(
        orchestrator="langgraph",
        nodes=AGENT_NODE_NAMES,
        final_decision_authority="human_placement_officer",
        autonomous_eligibility_allowed=False,
    )
