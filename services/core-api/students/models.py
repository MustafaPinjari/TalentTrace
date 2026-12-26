import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from tenants.models import TenantScopedModel


class Department(TenantScopedModel):
    """Institution-scoped academic department or branch catalog."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=24)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "students_department"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "code"],
                name="uniq_department_institution_code",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_department_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.code:
            self.code = self.code.strip().upper()
        if self.name:
            self.name = self.name.strip()

    def save(self, *args, **kwargs):
        if self.code:
            self.code = self.code.strip().upper()
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.code} · {self.name}"


class StudentProfile(TenantScopedModel):
    """Institution-scoped student academic and competency dossier profile."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        GRADUATED = "graduated", "Graduated"
        SUSPENDED = "suspended", "Suspended"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profiles",
    )
    department_ref = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="student_profiles",
    )
    enrollment_number = models.CharField(max_length=64)
    department = models.CharField(max_length=120)
    graduation_year = models.PositiveIntegerField(default=2026)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    github_username = models.CharField(max_length=100, blank=True)
    portfolio_url = models.URLField(blank=True)
    bio = models.TextField(blank=True)
    career_interests = models.JSONField(default=list, blank=True)
    soft_skills = models.JSONField(default=list, blank=True)
    is_recruiter_visible = models.BooleanField(
        default=False,
        help_text="Explicit student consent allowing scoped recruiters to inspect this dossier.",
    )
    onboarded_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_student_profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "students_profile"
        ordering = ["user__full_name", "user__email"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "user"],
                name="uniq_student_profile_institution_user",
            ),
            models.UniqueConstraint(
                fields=["institution", "enrollment_number"],
                name="uniq_student_enrollment_per_institution",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_student_profile_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.department_ref_id
            and self.institution_id
            and self.department_ref.institution_id != self.institution_id
        ):
            raise ValidationError("StudentProfile department must belong to the same institution.")

    def save(self, *args, **kwargs):
        if self.department_ref_id and not self.department:
            self.department = self.department_ref.name
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.user.get_display_name()} ({self.enrollment_number})"


class EducationRecord(TenantScopedModel):
    """Structured education history record tied to a student dossier."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="education_records",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="education_records",
    )
    degree = models.CharField(max_length=160)
    institution_name = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=160, blank=True)
    start_year = models.PositiveIntegerField()
    end_year = models.PositiveIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=32, blank=True)
    is_verified_by_institution = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "students_education_record"
        ordering = ["-start_year", "-created_at"]

    def clean(self) -> None:
        super().clean()
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("EducationRecord student must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return (
            self.student.is_recruiter_visible
            and self.student.status == StudentProfile.Status.ACTIVE
        )

    def __str__(self) -> str:
        return f"{self.degree} — {self.institution_name}"


class StudentImportBatch(TenantScopedModel):
    """Audit record for CSV bulk student import validation and commit operations."""

    class Status(models.TextChoices):
        DRY_RUN = "dry_run", "Dry Run Validation"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="student_import_batches",
    )
    filename = models.CharField(max_length=255)
    total_rows = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    errors_summary = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.DRY_RUN,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "students_import_batch"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Import({self.filename} [{self.status}] {self.created_count}+{self.updated_count})"
