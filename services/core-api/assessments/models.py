import uuid

from django.conf import settings
from django.db import models

from students.models import StudentProfile
from tenants.models import TenantScopedModel


class PracticalAssessment(TenantScopedModel):
    """Structured practical verification task owned by an institution."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    target_skill = models.CharField(max_length=120)
    difficulty = models.CharField(max_length=32, default="intermediate")
    prompt_spec = models.TextField()
    evaluation_rubric = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_assessments",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "assessments_practical_assessment"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.target_skill})"


class AssessmentAttempt(TenantScopedModel):
    """Student submission and review outcome for a practical assessment."""

    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        SUBMITTED = "submitted", "Submitted"
        PASSED = "passed", "Passed"
        NEEDS_WORK = "needs_work", "Needs Work"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(
        PracticalAssessment,
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assessment_attempts",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="assessment_attempts",
    )
    submission_url = models.URLField(blank=True)
    submission_notes = models.TextField(blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.ASSIGNED,
    )
    evaluator_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_assessment_attempts",
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "assessments_attempt"
        ordering = ["-created_at"]

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"{self.assessment.title} — {self.student.enrollment_number} ({self.status})"


AttemptStatus = AssessmentAttempt.Status
