import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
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
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_assessment_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.target_skill})"


class AssessmentQuestion(TenantScopedModel):
    """Individual structured question or coding prompt within a PracticalAssessment."""

    class QuestionType(models.TextChoices):
        CODING = "coding", "Coding Challenge"
        PRACTICAL = "practical", "Practical Task"
        SHORT_ANSWER = "short_answer", "Short Answer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(
        PracticalAssessment,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200)
    prompt = models.TextField()
    question_type = models.CharField(
        max_length=24,
        choices=QuestionType.choices,
        default=QuestionType.CODING,
    )
    starter_code = models.TextField(blank=True)
    max_score = models.PositiveSmallIntegerField(default=100)

    class Meta:
        db_table = "assessments_question"
        ordering = ["order", "title"]

    def clean(self) -> None:
        super().clean()
        if (
            self.assessment_id
            and self.institution_id
            and self.assessment.institution_id != self.institution_id
        ):
            raise ValidationError("AssessmentQuestion assessment must belong to the same institution.")

    def __str__(self) -> str:
        return f"{self.assessment.title} · Q{self.order}: {self.title}"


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
    submitted_answers = models.JSONField(default=dict, blank=True)
    execution_mode = models.CharField(max_length=40, default="manual_review")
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

    def clean(self) -> None:
        super().clean()
        if (
            self.assessment_id
            and self.institution_id
            and self.assessment.institution_id != self.institution_id
        ):
            raise ValidationError("AssessmentAttempt assessment must belong to the same institution.")
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("AssessmentAttempt student must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"{self.assessment.title} — {self.student.enrollment_number} ({self.status})"


AttemptStatus = AssessmentAttempt.Status
