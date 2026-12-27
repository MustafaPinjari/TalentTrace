import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from students.models import StudentProfile
from tenants.models import TenantScopedModel


class PlacementDrive(TenantScopedModel):
    """Campus hiring drive with structured skill benchmarks."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_name = models.CharField(max_length=160)
    role_title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    required_skills = models.JSONField(default=list, blank=True)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    location = models.CharField(max_length=120, blank=True)
    package_lpa = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_placement_drives",
    )
    is_recruiter_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "placements_drive"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_drive_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.company_name} — {self.role_title}"


class DriveApplication(TenantScopedModel):
    """Student drive candidacy pairing advisory AI score with mandatory human approval."""

    class HumanDecision(models.TextChoices):
        PENDING = "pending", "Pending Officer Review"
        APPROVED = "approved", "Approved by Officer"
        REJECTED = "rejected", "Rejected by Officer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="drive_applications",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="drive_applications",
    )
    ai_advisory_score = models.PositiveSmallIntegerField(default=0)
    ai_advisory_rationale = models.JSONField(default=dict, blank=True)
    human_decision = models.CharField(
        max_length=24,
        choices=HumanDecision.choices,
        default=HumanDecision.PENDING,
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="placement_decisions_made",
    )
    decision_reason = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "placements_drive_application"
        ordering = ["-ai_advisory_score", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["drive", "student"],
                name="uniq_drive_application_student",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_application_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.drive_id
            and self.institution_id
            and self.drive.institution_id != self.institution_id
        ):
            raise ValidationError("DriveApplication drive must belong to the same institution.")
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("DriveApplication student must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return (
            self.student.is_recruiter_visible
            and self.human_decision == self.HumanDecision.APPROVED
        )

    def __str__(self) -> str:
        return f"{self.student.enrollment_number} -> {self.drive.role_title} [{self.human_decision}]"


class InterviewRound(TenantScopedModel):
    """Scheduled multi-round interview tied to an officer-approved placement application."""

    class Stage(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        SYSTEM_DESIGN = "system_design", "System Design"
        BEHAVIORAL = "behavioral", "Behavioral"
        HR = "hr", "HR / Final"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        RESCHEDULED = "rescheduled", "Rescheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Recommendation(models.TextChoices):
        PENDING = "pending", "Pending Feedback"
        STRONG_YES = "strong_yes", "Strong Yes"
        YES = "yes", "Yes"
        HOLD = "hold", "Hold"
        NO = "no", "No"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        DriveApplication,
        on_delete=models.CASCADE,
        related_name="interviews",
    )
    drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.CASCADE,
        related_name="interviews",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="interviews",
    )
    round_number = models.PositiveSmallIntegerField(default=1)
    stage = models.CharField(max_length=24, choices=Stage.choices, default=Stage.TECHNICAL)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.SCHEDULED)
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=45)
    location_or_link = models.CharField(max_length=255, blank=True)
    interviewer_name = models.CharField(max_length=160)
    interviewer_email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)
    technical_score = models.PositiveSmallIntegerField(null=True, blank=True)
    recommendation = models.CharField(
        max_length=24,
        choices=Recommendation.choices,
        default=Recommendation.PENDING,
    )
    feedback = models.TextField(blank=True)
    history = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_interviews",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "placements_interview_round"
        ordering = ["scheduled_at", "round_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_interview_inst_id",
            ),
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return (
            self.student.is_recruiter_visible
            and self.application.human_decision == DriveApplication.HumanDecision.APPROVED
        )

    def __str__(self) -> str:
        return f"R{self.round_number} {self.stage} · {self.student.enrollment_number} ({self.status})"


class PlacementOffer(TenantScopedModel):
    """Confidential placement offer with T&P approval gate & student acceptance workflow."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending T&P Approval"
        RELEASED = "released", "Released to Student"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Declined by Student"
        WITHDRAWN = "withdrawn", "Withdrawn"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        DriveApplication,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    role_title = models.CharField(max_length=160)
    compensation_lpa = models.CharField(max_length=64)
    compensation_details = models.TextField(blank=True)
    joining_date = models.DateField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    offered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="offers_created",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="offers_approved",
    )
    decision_notes = models.TextField(blank=True)
    status_history = models.JSONField(default=list, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "placements_offer"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_offer_inst_id",
            ),
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"Offer {self.role_title} ({self.student.enrollment_number}) [{self.status}]"


DriveStatus = PlacementDrive.Status
