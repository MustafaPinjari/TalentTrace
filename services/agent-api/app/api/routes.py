from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.graphs.orchestrator import AGENT_NODE_NAMES, orchestrator_graph
from app.schemas.health import GraphMetadataResponse, HealthResponse

router = APIRouter()


class AnalyzeEvidenceRequest(BaseModel):
    tenant_id: str
    student_id: str
    title: str
    kind: str = "repository"
    source_url: str = ""
    summary: str
    claimed_skills: list[str] = Field(default_factory=list)


class SkillGapRequest(BaseModel):
    tenant_id: str
    student_id: str
    target_role: str = "Backend Software Engineer"
    required_skills: list[str] = Field(default_factory=list)
    student_skills: list[dict[str, Any]] = Field(default_factory=list)


class AdvisoryShortlistRequest(BaseModel):
    tenant_id: str
    student_id: str
    drive_role: str
    required_skills: list[str] = Field(default_factory=list)
    min_cgpa: float = 0.0
    student_cgpa: float = 0.0
    student_skills: list[dict[str, Any]] = Field(default_factory=list)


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


@router.post("/api/v1/orchestration/analyze-evidence", tags=["Orchestration"])
def analyze_evidence(payload: AnalyzeEvidenceRequest) -> dict[str, Any]:
    result = orchestrator_graph.invoke(
        {
            "tenant_id": payload.tenant_id,
            "student_id": payload.student_id,
            "workflow_goal": "analyze_evidence",
            "evidence_title": payload.title,
            "evidence_kind": payload.kind,
            "evidence_url": payload.source_url,
            "evidence_summary": payload.summary,
            "claimed_skills": payload.claimed_skills,
        }
    )
    signals = result.get("evidence_signals", {})
    return {
        "source": "agent-api-langgraph",
        "detected_signals": signals.get("detected_signals", []),
        "suggested_confidence": signals.get("suggested_confidence", 50),
        "summary": signals.get("summary", ""),
        "governance_flags": result.get("governance_flags", []),
        "requires_human_approval": result.get("requires_human_approval", True),
        "final_decision_authority": result.get(
            "final_decision_authority", "human_placement_officer"
        ),
    }


@router.post("/api/v1/orchestration/skill-gap", tags=["Orchestration"])
def compute_skill_gap(payload: SkillGapRequest) -> dict[str, Any]:
    result = orchestrator_graph.invoke(
        {
            "tenant_id": payload.tenant_id,
            "student_id": payload.student_id,
            "workflow_goal": "skill_gap",
            "target_role": payload.target_role,
            "required_skills": payload.required_skills,
            "student_skills": payload.student_skills,
        }
    )
    verification = result.get("verification_summary", {})
    return {
        "target_role": payload.target_role,
        "matched_skills": verification.get("matched_skills", []),
        "missing_skills": verification.get("missing_skills", []),
        "readiness_score": verification.get("readiness_score", 0),
        "learning_path": result.get("learning_path", []),
        "requires_human_approval": result.get("requires_human_approval", True),
        "final_decision_authority": result.get(
            "final_decision_authority", "human_placement_officer"
        ),
    }


@router.post("/api/v1/orchestration/advisory-shortlist", tags=["Orchestration"])
def compute_advisory_shortlist(payload: AdvisoryShortlistRequest) -> dict[str, Any]:
    result = orchestrator_graph.invoke(
        {
            "tenant_id": payload.tenant_id,
            "student_id": payload.student_id,
            "workflow_goal": "advisory_shortlist",
            "target_role": payload.drive_role,
            "required_skills": payload.required_skills,
            "min_cgpa": payload.min_cgpa,
            "student_cgpa": payload.student_cgpa,
            "student_skills": payload.student_skills,
        }
    )
    shortlist = result.get("advisory_shortlist", {})
    return {
        "advisory_score": shortlist.get("advisory_score", 0),
        "matched_verified_skills": shortlist.get("matched_verified_skills", []),
        "cgpa_meets_threshold": shortlist.get("cgpa_meets_threshold", False),
        "requires_human_approval": result.get("requires_human_approval", True),
        "final_decision_authority": result.get(
            "final_decision_authority", "human_placement_officer"
        ),
    }
