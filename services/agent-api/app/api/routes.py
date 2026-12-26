from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.graphs.orchestrator import AGENT_NODE_NAMES, orchestrator_graph
from app.schemas.health import GraphMetadataResponse, HealthResponse
from app.services.llm_provider import llm_provider

router = APIRouter()


class AnalyzeEvidenceRequest(BaseModel):
    tenant_id: str
    student_id: str
    title: str
    kind: str = "repository"
    source_url: str = ""
    summary: str
    claimed_skills: list[str] = Field(default_factory=list)


class AnalyzeJobRequest(BaseModel):
    tenant_id: str
    role_title: str
    description: str
    required_skills: list[str] = Field(default_factory=list)


class SkillGapRequest(BaseModel):
    tenant_id: str
    student_id: str
    target_role: str = "Backend Software Engineer"
    job_description: str = ""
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
    return HealthResponse(
        status="ok",
        service="agent-api",
        orchestrator_ready=True,
        inference_mode=llm_provider.inference_mode,
    )


@router.get(
    "/api/v1/orchestration/graph",
    response_model=GraphMetadataResponse,
    tags=["Orchestration"],
)
def get_orchestration_graph() -> GraphMetadataResponse:
    return GraphMetadataResponse(
        orchestrator="langgraph",
        nodes=AGENT_NODE_NAMES,
        conditional_routing=True,
        inference_mode=llm_provider.inference_mode,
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
    verification = result.get("verification_summary", {})
    return {
        "source": "agent-api-langgraph",
        "inference_mode": result.get("inference_mode", llm_provider.inference_mode),
        "detected_signals": signals.get("detected_signals", []),
        "suggested_confidence": verification.get(
            "advisory_confidence", signals.get("suggested_confidence", 50)
        ),
        "inferred_level": verification.get("inferred_level", "intermediate"),
        "quality_tier": signals.get("quality_tier", "moderate"),
        "missing_metadata": signals.get("missing_metadata", []),
        "recommended_action": signals.get("recommended_action", "manual_review"),
        "summary": signals.get("summary", ""),
        "execution_trace": result.get("execution_trace", []),
        "governance_flags": result.get("governance_flags", []),
        "requires_human_approval": result.get("requires_human_approval", True),
        "final_decision_authority": result.get(
            "final_decision_authority", "human_placement_officer"
        ),
    }


@router.post("/api/v1/orchestration/analyze-job", tags=["Orchestration"])
def analyze_job(payload: AnalyzeJobRequest) -> dict[str, Any]:
    result = orchestrator_graph.invoke(
        {
            "tenant_id": payload.tenant_id,
            "workflow_goal": "analyze_job",
            "target_role": payload.role_title,
            "job_description": payload.description,
            "required_skills": payload.required_skills,
        }
    )
    benchmarks = result.get("industry_benchmarks", {})
    return {
        "role_title": benchmarks.get("role_title", payload.role_title),
        "extracted_skills": benchmarks.get("extracted_skills", []),
        "demand_summary": benchmarks.get("demand_summary", ""),
        "inference_mode": result.get("inference_mode", llm_provider.inference_mode),
        "execution_trace": result.get("execution_trace", []),
    }


@router.post("/api/v1/orchestration/skill-gap", tags=["Orchestration"])
def compute_skill_gap(payload: SkillGapRequest) -> dict[str, Any]:
    result = orchestrator_graph.invoke(
        {
            "tenant_id": payload.tenant_id,
            "student_id": payload.student_id,
            "workflow_goal": "skill_gap",
            "target_role": payload.target_role,
            "job_description": payload.job_description,
            "required_skills": payload.required_skills,
            "student_skills": payload.student_skills,
        }
    )
    gap = result.get("skill_gap_summary", {})
    return {
        "target_role": gap.get("target_role", payload.target_role),
        "matched_skills": gap.get("matched_skills", []),
        "missing_skills": gap.get("missing_skills", []),
        "unverified_claimed_skills": gap.get("unverified_claimed_skills", []),
        "readiness_score": gap.get("readiness_score", 0),
        "gap_details": gap.get("gap_details", []),
        "learning_path": result.get("learning_path", []),
        "inference_mode": result.get("inference_mode", llm_provider.inference_mode),
        "execution_trace": result.get("execution_trace", []),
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
        "missing_evidence": shortlist.get("missing_evidence", []),
        "cgpa_meets_threshold": shortlist.get("cgpa_meets_threshold", False),
        "explanation": shortlist.get("explanation", ""),
        "inference_mode": result.get("inference_mode", llm_provider.inference_mode),
        "execution_trace": result.get("execution_trace", []),
        "requires_human_approval": result.get("requires_human_approval", True),
        "final_decision_authority": result.get(
            "final_decision_authority", "human_placement_officer"
        ),
    }
