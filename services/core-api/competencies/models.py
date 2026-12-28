from __future__ import annotations

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from evidence.models import EvidenceArtifact
from students.models import StudentProfile
from tenants.models import TenantScopedModel


class CompetencyTaxonomy(TenantScopedModel):
    """Structured competency taxonomy catalog scoped per institution."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    skill_name = models.CharField(max_length=120)
    category = models.CharField(max_length=80, default="Engineering")
    description = models.TextField(blank=True)
    benchmark_criteria = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "competencies_taxonomy"
        ordering = ["category", "skill_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "skill_name"],
                name="uniq_taxonomy_institution_skill",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_taxonomy_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.category} · {self.skill_name}"


class SkillCompetency(TenantScopedModel):
    """Student skill record separating claimed, AI-inferred, and human-verified states."""

    class Proficiency(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"
        EXPERT = "expert", "Expert"

    class VerificationState(models.TextChoices):
        CLAIMED = "claimed", "Student Claimed"
        AI_INFERRED = "ai_inferred", "AI Inferred (Advisory)"
        ASSESSMENT_PENDING = "assessment_pending", "Assessment Pending"
        ASSESSED = "assessed", "Assessed"
        PENDING_HUMAN_APPROVAL = "pending_human_approval", "Pending Human Approval"
        VERIFIED = "verified", "Human Verified"
        FAILED = "failed", "Failed Verification"
        EXPIRED = "expired", "Verification Expired"
        REJECTED = "rejected", "Rejected"
        REASSESSMENT_REQUIRED = "reassessment_required", "Reassessment Required"
        GAP = "gap", "Identified Gap"

    class AppealStatus(models.TextChoices):
        NONE = "none", "No Appeal"
        REQUESTED = "requested", "Appeal / Reassessment Requested"
        UNDER_REVIEW = "under_review", "Under Officer Review"
        RESOLVED = "resolved", "Resolved"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="skill_competencies",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="skill_competencies",
    )
    taxonomy_item = models.ForeignKey(
        CompetencyTaxonomy,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="student_competencies",
    )
    skill_name = models.CharField(max_length=120)
    category = models.CharField(max_length=80, default="Engineering")
    claimed_level = models.CharField(
        max_length=24,
        choices=Proficiency.choices,
        default=Proficiency.INTERMEDIATE,
    )
    ai_inferred_level = models.CharField(
        max_length=24,
        choices=Proficiency.choices,
        blank=True,
    )
    ai_confidence_score = models.PositiveSmallIntegerField(default=0)
    ai_rationale = models.JSONField(default=dict, blank=True)
    verified_level = models.CharField(
        max_length=24,
        choices=Proficiency.choices,
        blank=True,
    )
    confidence_score = models.PositiveSmallIntegerField(default=0)
    verification_state = models.CharField(
        max_length=24,
        choices=VerificationState.choices,
        default=VerificationState.CLAIMED,
    )
    evidence_artifacts = models.ManyToManyField(
        EvidenceArtifact,
        blank=True,
        related_name="competencies",
    )
    learning_recommendation = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verified_skill_competencies",
    )
    last_assessment_attempt = models.ForeignKey(
        "assessments.AssessmentAttempt",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="competency_outcomes",
    )
    reassessment_count = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    appeal_status = models.CharField(
        max_length=24,
        choices=AppealStatus.choices,
        default=AppealStatus.NONE,
    )
    appeal_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Authoritative lifecycle transition map; certificates or AI alone can never reach VERIFIED.
    ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
        VerificationState.CLAIMED: frozenset(
            {
                VerificationState.AI_INFERRED,
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.ASSESSED,
                VerificationState.REJECTED,
                VerificationState.GAP,
            }
        ),
        VerificationState.AI_INFERRED: frozenset(
            {
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.ASSESSED,
                VerificationState.PENDING_HUMAN_APPROVAL,
                VerificationState.REJECTED,
                VerificationState.GAP,
            }
        ),
        VerificationState.ASSESSMENT_PENDING: frozenset(
            {
                VerificationState.ASSESSED,
                VerificationState.FAILED,
                VerificationState.PENDING_HUMAN_APPROVAL,
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.EXPIRED,
            }
        ),
        VerificationState.ASSESSED: frozenset(
            {
                VerificationState.PENDING_HUMAN_APPROVAL,
                VerificationState.VERIFIED,
                VerificationState.FAILED,
                VerificationState.REJECTED,
                VerificationState.REASSESSMENT_REQUIRED,
            }
        ),
        VerificationState.PENDING_HUMAN_APPROVAL: frozenset(
            {
                VerificationState.VERIFIED,
                VerificationState.REJECTED,
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.FAILED,
            }
        ),
        VerificationState.VERIFIED: frozenset(
            {
                VerificationState.EXPIRED,
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.REJECTED,
            }
        ),
        VerificationState.FAILED: frozenset(
            {
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.PENDING_HUMAN_APPROVAL,
                VerificationState.VERIFIED,
                VerificationState.REJECTED,
            }
        ),
        VerificationState.REJECTED: frozenset(
            {
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.PENDING_HUMAN_APPROVAL,
            }
        ),
        VerificationState.EXPIRED: frozenset(
            {
                VerificationState.REASSESSMENT_REQUIRED,
                VerificationState.ASSESSMENT_PENDING,
            }
        ),
        VerificationState.REASSESSMENT_REQUIRED: frozenset(
            {
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.ASSESSED,
                VerificationState.PENDING_HUMAN_APPROVAL,
            }
        ),
        VerificationState.GAP: frozenset(
            {
                VerificationState.CLAIMED,
                VerificationState.ASSESSMENT_PENDING,
                VerificationState.AI_INFERRED,
            }
        ),
    }

    class Meta:
        db_table = "competencies_skill_competency"
        ordering = ["-confidence_score", "skill_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "student", "skill_name"],
                name="uniq_competency_student_skill",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_competency_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("SkillCompetency student must belong to the same institution.")
        if (
            self.taxonomy_item_id
            and self.institution_id
            and self.taxonomy_item.institution_id != self.institution_id
        ):
            raise ValidationError("SkillCompetency taxonomy item must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def transition_to(
        self,
        new_state: str,
        *,
        actor=None,
        actor_type: str = "system",
        rationale: str = "",
        confidence_score: int | None = None,
        evidence_ids: list[str] | None = None,
    ) -> CompetencyHistory | None:
        """Validates controlled lifecycle transitions and records immutable provenance history."""
        if new_state == self.verification_state:
            return None
        allowed = self.ALLOWED_TRANSITIONS.get(self.verification_state, frozenset())
        if new_state not in allowed:
            raise ValidationError(
                f"Invalid competency transition: '{self.verification_state}' -> '{new_state}'."
            )
        if new_state == self.VerificationState.VERIFIED and actor_type in {"agent", "certificate"}:
            raise ValidationError(
                "Certificates and AI inferences cannot automatically mark a competency verified."
            )
        prev = self.verification_state
        self.verification_state = new_state
        if confidence_score is not None:
            self.confidence_score = max(0, min(100, int(confidence_score)))
        self.save()
        return CompetencyHistory.objects.create(
            institution=self.institution,
            user=self.user,
            competency=self,
            actor=actor,
            actor_type=actor_type,
            previous_state=prev,
            new_state=new_state,
            confidence_score=self.confidence_score,
            rationale=rationale,
            evidence_ids=evidence_ids or [],
        )

    def __str__(self) -> str:
        return f"{self.student.enrollment_number} · {self.skill_name} ({self.verification_state})"


class CompetencyHistory(TenantScopedModel):
    """Provenance log recording every competency transition and supporting evidence."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="competency_history",
    )
    competency = models.ForeignKey(
        SkillCompetency,
        on_delete=models.CASCADE,
        related_name="history",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="competency_history_actions",
    )
    actor_type = models.CharField(max_length=16, default="user")
    previous_state = models.CharField(max_length=24, blank=True)
    new_state = models.CharField(max_length=24)
    confidence_score = models.PositiveSmallIntegerField(default=0)
    rationale = models.TextField(blank=True)
    evidence_ids = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "competencies_history"
        ordering = ["-created_at"]

    def clean(self) -> None:
        super().clean()
        if (
            self.competency_id
            and self.institution_id
            and self.competency.institution_id != self.institution_id
        ):
            raise ValidationError("CompetencyHistory competency must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return self.competency.student.is_recruiter_visible


SkillProficiency = SkillCompetency.Proficiency
