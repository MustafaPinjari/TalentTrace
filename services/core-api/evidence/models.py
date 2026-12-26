import hashlib
import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from students.models import StudentProfile
from tenants.models import TenantScopedModel

ALLOWED_EVIDENCE_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".md",
    ".txt",
    ".zip",
}
MAX_EVIDENCE_FILE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_evidence_attachment(uploaded_file) -> None:
    """Validate uploaded evidence attachments to reject scripts and oversized blobs."""
    if uploaded_file is None:
        return
    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EVIDENCE_EXTENSIONS)}"
        )
    if uploaded_file.size > MAX_EVIDENCE_FILE_BYTES:
        raise ValidationError("Evidence attachment exceeds the 5 MB limit.")


class EvidenceArtifact(TenantScopedModel):
    """Submitted student proof artifact (repo, project, certificate, internship, demo)."""

    class Kind(models.TextChoices):
        REPOSITORY = "repository", "Code Repository"
        PROJECT = "project", "Academic / Capstone Project"
        CERTIFICATE = "certificate", "Verified Certificate"
        INTERNSHIP = "internship", "Internship Record"
        ASSESSMENT = "assessment", "Assessment Result"
        DEMONSTRATION = "demonstration", "Technical Demonstration"
        PORTFOLIO = "portfolio", "Portfolio Link"

    class VerificationStatus(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ANALYZED = "analyzed", "AI Analyzed (Pending Review)"
        VERIFIED = "verified", "Verified"
        FLAGGED = "flagged", "Flagged for Revision"
        REJECTED = "rejected", "Rejected"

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
    attachment = models.FileField(
        upload_to="evidence/%Y/%m/",
        null=True,
        blank=True,
        validators=[validate_evidence_attachment],
    )
    original_filename = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=120, blank=True)
    file_size_bytes = models.PositiveIntegerField(default=0)
    sha256_fingerprint = models.CharField(max_length=64, editable=False)
    verification_status = models.CharField(
        max_length=24,
        choices=VerificationStatus.choices,
        default=VerificationStatus.SUBMITTED,
    )
    ai_confidence_score = models.PositiveSmallIntegerField(default=0)
    missing_metadata = models.JSONField(default=list, blank=True)
    ai_analysis_notes = models.JSONField(default=dict, blank=True)
    rejection_reason = models.TextField(blank=True)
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
        raw = (
            f"{self.institution_id}|{self.user_id}|{self.kind}|"
            f"{self.title}|{self.source_url}|{self.summary}|{self.original_filename}|{self.file_size_bytes}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        if self.attachment and hasattr(self.attachment, "name"):
            self.original_filename = self.original_filename or os.path.basename(
                self.attachment.name
            )
            try:
                self.file_size_bytes = self.attachment.size or self.file_size_bytes
            except (OSError, ValueError):
                pass
        self.sha256_fingerprint = self.compute_fingerprint()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.title} ({self.verification_status})"
