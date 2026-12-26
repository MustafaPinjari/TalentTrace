"""Pydantic structured output contracts for all 7 TalentTrace LangGraph agents."""

from typing import Literal

from pydantic import BaseModel, Field


class EvidenceAssessmentOutput(BaseModel):
    node: Literal["evidence_intelligence"] = "evidence_intelligence"
    detected_signals: list[str] = Field(default_factory=list)
    has_source_uri: bool = False
    quality_tier: Literal["high", "moderate", "low"] = "moderate"
    missing_metadata: list[str] = Field(default_factory=list)
    suggested_confidence: int = Field(ge=0, le=100)
    recommended_action: Literal["verify_candidate", "request_details", "manual_review"] = (
        "manual_review"
    )
    summary: str
    inference_mode: str = "deterministic_dev_adapter"


class CompetencyVerificationOutput(BaseModel):
    node: Literal["competency_verification"] = "competency_verification"
    matched_taxonomy_skills: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    inferred_level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    advisory_confidence: int = Field(ge=0, le=100)
    human_review_required: Literal[True] = True
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    readiness_score: int = Field(ge=0, le=100, default=0)


class IndustryIntelligenceOutput(BaseModel):
    node: Literal["industry_intelligence"] = "industry_intelligence"
    role_title: str
    extracted_skills: list[str] = Field(default_factory=list)
    demand_summary: str
    inference_mode: str = "deterministic_dev_adapter"


class SkillGapDetailOutput(BaseModel):
    skill: str
    priority: Literal["critical", "recommended"] = "critical"
    what_is_missing: str
    why_it_matters: str
    what_to_do: str
    demonstrating_evidence: str


class SkillGapOutput(BaseModel):
    node: Literal["skill_gap_analysis"] = "skill_gap_analysis"
    target_role: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    unverified_claimed_skills: list[str] = Field(default_factory=list)
    readiness_score: int = Field(ge=0, le=100)
    gap_details: list[SkillGapDetailOutput] = Field(default_factory=list)


class LearningMilestoneOutput(BaseModel):
    skill: str
    priority: str
    milestone: str
    recommended_project: str
    recommended_assessment: str
    suggested_check: str


class PlacementShortlistOutput(BaseModel):
    node: Literal["placement_operations"] = "placement_operations"
    advisory_score: int = Field(ge=0, le=100)
    matched_verified_skills: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    cgpa_meets_threshold: bool
    explanation: str
    requires_human_approval: Literal[True] = True
    final_decision_authority: Literal["human_placement_officer"] = (
        "human_placement_officer"
    )
