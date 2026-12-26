from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "agent-api"
    orchestrator_ready: bool = True
    inference_mode: str = "deterministic_dev_adapter"


class GraphMetadataResponse(BaseModel):
    orchestrator: str = "langgraph"
    nodes: list[str]
    conditional_routing: bool = True
    inference_mode: str = "deterministic_dev_adapter"
    final_decision_authority: Literal["human_placement_officer"] = (
        "human_placement_officer"
    )
    autonomous_eligibility_allowed: bool = Field(
        default=False,
        description="Agents provide advisory signals only; human approval is mandatory.",
    )
