import uuid

from django.conf import settings
from django.db import models

from tenants.models import TenantScopedModel


class StudentProfile(TenantScopedModel):
    """Institution-scoped student academic and competency dossier profile."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profiles",
    )
    enrollment_number = models.CharField(max_length=64)
    department = models.CharField(max_length=120)
    graduation_year = models.PositiveIntegerField(default=2026)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    github_username = models.CharField(max_length=100, blank=True)
    portfolio_url = models.URLField(blank=True)
    bio = models.TextField(blank=True)
    career_interests = models.JSONField(default=list, blank=True)
    soft_skills = models.JSONField(default=list, blank=True)
    is_recruiter_visible = models.BooleanField(
        default=False,
        help_text="Explicit student consent allowing scoped recruiters to inspect this dossier.",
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
        ]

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

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"{self.degree} — {self.institution_name}"
