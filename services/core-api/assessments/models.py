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


class QuestionBankItem(TenantScopedModel):
    """Reusable, versioned question bank mapped to competency taxonomy & evaluation rubrics."""

    class QuestionType(models.TextChoices):
        CONCEPTUAL = "conceptual", "Conceptual"
        DEBUGGING = "debugging", "Debugging"
        CODING = "coding", "Coding"
        SQL_ORM = "sql_orm", "SQL / Django ORM"
        API_DESIGN = "api_design", "API Design"
        SECURITY = "security", "Security"
        PRACTICAL = "practical", "Practical Scenario"

    class Difficulty(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    taxonomy_item = models.ForeignKey(
        "competencies.CompetencyTaxonomy",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="question_bank_items",
    )
    skill_name = models.CharField(max_length=120)
    subskill = models.CharField(max_length=120, blank=True)
    difficulty = models.CharField(
        max_length=24,
        choices=Difficulty.choices,
        default=Difficulty.INTERMEDIATE,
    )
    question_type = models.CharField(
        max_length=24,
        choices=QuestionType.choices,
        default=QuestionType.CODING,
    )
    title = models.CharField(max_length=200)
    prompt_template = models.TextField(
        help_text="Supports {{param}} placeholders resolved dynamically from parameter_pool."
    )
    parameter_pool = models.JSONField(default=dict, blank=True)
    starter_code = models.TextField(blank=True)
    expected_outcomes = models.JSONField(default=list, blank=True)
    evaluation_rubric = models.JSONField(default=list, blank=True)
    hidden_test_suite = models.JSONField(
        default=dict,
        blank=True,
        help_text="Internal deterministic test assertions/pytest script; strictly excluded from student serializers.",
    )
    runtime = models.CharField(max_length=32, default="python-3.12")
    time_limit_seconds = models.PositiveIntegerField(default=600)
    max_marks = models.PositiveSmallIntegerField(default=25)
    weight = models.DecimalField(max_digits=4, decimal_places=2, default=1.00)
    version = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_question_bank_items",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "assessments_question_bank"
        ordering = ["skill_name", "difficulty", "-version", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_question_bank_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.taxonomy_item_id
            and self.institution_id
            and self.taxonomy_item.institution_id != self.institution_id
        ):
            raise ValidationError("QuestionBankItem taxonomy_item must belong to the same institution.")

    def __str__(self) -> str:
        return f"[{self.skill_name} · {self.difficulty} · v{self.version}] {self.title}"


class AssessmentAssignment(TenantScopedModel):
    """Automatically or manually assigned verification challenge for a student competency/evidence."""

    class TriggerReason(models.TextChoices):
        SKILL_CLAIM = "skill_claim", "Skill Claim"
        CERTIFICATE_UPLOAD = "certificate_upload", "Certificate Upload"
        REASSESSMENT = "reassessment", "Reassessment"
        MANUAL = "manual", "Staff Assigned"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending Start"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="assessment_assignments",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assessment_assignments",
    )
    competency = models.ForeignKey(
        "competencies.SkillCompetency",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assessment_assignments",
    )
    evidence_artifact = models.ForeignKey(
        "evidence.EvidenceArtifact",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assessment_assignments",
    )
    assessment = models.ForeignKey(
        "assessments.PracticalAssessment",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assignments",
    )
    target_skill = models.CharField(max_length=120)
    difficulty = models.CharField(max_length=24, default="intermediate")
    question_count = models.PositiveSmallIntegerField(default=3)
    time_limit_seconds = models.PositiveIntegerField(default=1200)
    max_attempts = models.PositiveSmallIntegerField(default=3)
    attempts_used = models.PositiveSmallIntegerField(default=0)
    trigger_reason = models.CharField(
        max_length=32,
        choices=TriggerReason.choices,
        default=TriggerReason.SKILL_CLAIM,
    )
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.PENDING,
    )
    due_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_assessments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "assessments_assignment"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_assignment_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("AssessmentAssignment student must belong to the same institution.")
        if (
            self.competency_id
            and self.institution_id
            and self.competency.institution_id != self.institution_id
        ):
            raise ValidationError("AssessmentAssignment competency must belong to the same institution.")

    def __str__(self) -> str:
        return f"{self.student.enrollment_number} · {self.target_skill} ({self.status})"


class AssessmentAttempt(TenantScopedModel):
    """Student submission and review outcome for a practical assessment."""

    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        SUBMITTED = "submitted", "Submitted"
        PASSED = "passed", "Passed"
        NEEDS_WORK = "needs_work", "Needs Work"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        AssessmentAssignment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="attempts",
    )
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
    attempt_number = models.PositiveSmallIntegerField(default=1)
    config_version = models.CharField(max_length=40, default="v1-randomized")
    question_snapshot = models.JSONField(default=list, blank=True)
    hidden_test_snapshot = models.JSONField(default=list, blank=True)
    time_limit_seconds = models.PositiveIntegerField(default=1200)
    started_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    submission_url = models.URLField(blank=True)
    submission_notes = models.TextField(blank=True)
    submitted_code = models.TextField(blank=True)
    submitted_answers = models.JSONField(default=dict, blank=True)
    submission_sha256 = models.CharField(max_length=64, blank=True)
    execution_mode = models.CharField(max_length=40, default="manual_review")
    environment_version = models.CharField(max_length=64, default="core-api-v1")
    duration_ms = models.PositiveIntegerField(default=0)
    deterministic_score = models.PositiveSmallIntegerField(default=0)
    weighted_breakdown = models.JSONField(default=dict, blank=True)
    runner_job_id = models.UUIDField(null=True, blank=True)
    runner_result = models.JSONField(default=dict, blank=True)
    plagiarism_score = models.PositiveSmallIntegerField(default=0)
    plagiarism_signals = models.JSONField(default=dict, blank=True)
    integrity_telemetry = models.JSONField(default=dict, blank=True)
    integrity_flags = models.JSONField(default=list, blank=True)
    integrity_status = models.CharField(max_length=24, default="clean")
    code_defense_questions = models.JSONField(default=list, blank=True)
    code_defense_answers = models.JSONField(default=list, blank=True)
    code_defense_evaluation = models.JSONField(default=dict, blank=True)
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
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_attempt_inst_id",
            ),
        ]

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
