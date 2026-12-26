import uuid

from django.conf import settings
from django.db import models

from evidence.models import EvidenceArtifact
from students.models import StudentProfile
from tenants.models import TenantScopedModel


class SkillCompetency(TenantScopedModel):
    """Student skill record linking claimed proficiency to verified evidence."""

    class Proficiency(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    class VerificationState(models.TextChoices):
        CLAIMED = "claimed", "Claimed"
        ASSESSED = "assessed", "Assessed"
        VERIFIED = "verified", "Verified"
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
    skill_name = models.CharField(max_length=120)
    category = models.CharField(max_length=80, default="Engineering")
    claimed_level = models.CharField(
        max_length=24,
        choices=Proficiency.choices,
        default=Proficiency.INTERMEDIATE,
    )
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
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"{self.student.enrollment_number} · {self.skill_name} ({self.verification_state})"


SkillProficiency = SkillCompetency.Proficiency
