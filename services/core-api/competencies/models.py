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

    class VerificationState(models.TextChoices):
        CLAIMED = "claimed", "Student Claimed"
        AI_INFERRED = "ai_inferred", "AI Inferred (Advisory)"
        ASSESSED = "assessed", "Assessed"
        VERIFIED = "verified", "Human Verified"
        GAP = "gap", "Identified Gap"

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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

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
