"""Tenant-scoped Achievement Badge definitions and verified student badge awards."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from assessments.models import AssessmentAttempt
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from students.models import StudentProfile
from tenants.models import TenantScopedModel


class BadgeDefinition(TenantScopedModel):
    """Institution-scoped badge catalog entry mapped 1-to-1 to authentic artwork."""

    class BadgeGroup(models.TextChoices):
        TECHNICAL = "technical", "Technical Badges"
        ACHIEVEMENT = "achievement", "Achievement Badges"
        MILESTONE = "milestone", "Milestone Badges"

    class Rarity(models.TextChoices):
        COMMON = "common", "Common"
        RARE = "rare", "Rare"
        EPIC = "epic", "Epic"
        LEGENDARY = "legendary", "Legendary"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=80)
    name = models.CharField(max_length=120)
    description = models.TextField()
    category = models.CharField(max_length=60, default="General")
    badge_group = models.CharField(
        max_length=24,
        choices=BadgeGroup.choices,
        default=BadgeGroup.TECHNICAL,
    )
    image_path = models.CharField(max_length=255)
    mobile_asset = models.CharField(max_length=255)
    source_filename = models.CharField(max_length=180, blank=True)
    unlock_criteria = models.TextField()
    rarity = models.CharField(
        max_length=24,
        choices=Rarity.choices,
        default=Rarity.COMMON,
    )
    verification_requirement = models.CharField(max_length=200)
    target_skill = models.CharField(max_length=120, blank=True)
    rule_type = models.CharField(max_length=48, default="skill_verified")
    threshold = models.JSONField(default=dict, blank=True)
    is_core_22 = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "badges_definition"
        ordering = ["sort_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "slug"],
                name="uniq_badge_def_inst_slug",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_badge_def_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.badge_group})"


class StudentBadgeAward(TenantScopedModel):
    """Server-verified badge award issued strictly from approved competency/assessment/evidence records."""

    class Status(models.TextChoices):
        EARNED = "earned", "Earned"
        REVOKED = "revoked", "Revoked"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="badge_awards",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="badge_awards",
    )
    badge = models.ForeignKey(
        BadgeDefinition,
        on_delete=models.CASCADE,
        related_name="awards",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.EARNED,
    )
    competency = models.ForeignKey(
        SkillCompetency,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="badge_awards",
    )
    assessment_attempt = models.ForeignKey(
        AssessmentAttempt,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="badge_awards",
    )
    evidence = models.ForeignKey(
        EvidenceArtifact,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="badge_awards",
    )
    verification_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    awarded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="badges_awarded",
    )
    award_reason = models.TextField(blank=True)
    earned_at = models.DateTimeField(auto_now_add=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="badges_revoked",
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    revocation_reason = models.TextField(blank=True)

    class Meta:
        db_table = "badges_award"
        ordering = ["-earned_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "student", "badge"],
                name="uniq_student_badge_award",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_badge_award_inst_id",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.student_id and self.institution_id and self.student.institution_id != self.institution_id:
            raise ValidationError("StudentBadgeAward student must belong to the same institution.")
        if self.badge_id and self.institution_id and self.badge.institution_id != self.institution_id:
            raise ValidationError("StudentBadgeAward badge must belong to the same institution.")

    @property
    def is_recruiter_visible(self) -> bool:
        return self.status == self.Status.EARNED and self.student.is_recruiter_visible

    def __str__(self) -> str:
        return f"{self.student.enrollment_number} · {self.badge.name} [{self.status}]"
