import hashlib
import uuid

from django.conf import settings
from django.db import models

from students.models import StudentProfile
from tenants.models import TenantScopedModel


class EvidenceArtifact(TenantScopedModel):
    """Submitted student proof artifact (repo, project, certificate, internship)."""

    class Kind(models.TextChoices):
        REPOSITORY = "repository", "Code Repository"
        PROJECT = "project", "Academic / Capstone Project"
        CERTIFICATE = "certificate", "Verified Certificate"
        INTERNSHIP = "internship", "Internship Record"

    class VerificationStatus(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ANALYZED = "analyzed", "AI Analyzed (Pending Review)"
        VERIFIED = "verified", "Verified"
        FLAGGED = "flagged", "Flagged for Revision"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="evidence_artifacts",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="evidence_artifacts",
    )
    kind = models.CharField(max_length=24, choices=Kind.choices, default=Kind.REPOSITORY)
    title = models.CharField(max_length=200)
    source_url = models.URLField(blank=True)
    summary = models.TextField()
    claimed_skills = models.JSONField(default=list, blank=True)
    sha256_fingerprint = models.CharField(max_length=64, editable=False)
    verification_status = models.CharField(
        max_length=24,
        choices=VerificationStatus.choices,
        default=VerificationStatus.SUBMITTED,
    )
    ai_analysis_notes = models.JSONField(default=dict, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verified_evidence_artifacts",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "evidence_artifact"
        ordering = ["-created_at"]

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible

    def compute_fingerprint(self) -> str:
        raw = f"{self.institution_id}|{self.user_id}|{self.kind}|{self.title}|{self.source_url}|{self.summary}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        self.sha256_fingerprint = self.compute_fingerprint()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.title} ({self.verification_status})"
