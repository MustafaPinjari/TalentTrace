import hashlib
import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from django.db.models.fields.files import FieldFile

from evidence.validators import (
    ALLOWED_EVIDENCE_EXTENSIONS,
    MAX_EVIDENCE_FILE_BYTES,
    sanitize_uploaded_filename,
    validate_evidence_attachment,
)
from students.models import StudentProfile
from tenants.models import TenantScopedModel


def compute_file_sha256(file_field) -> str:
    """Stream-compute SHA-256 hex digest of an uploaded or stored file without exhausting memory."""
    if not file_field:
        return ""

    hasher = hashlib.sha256()
    pos = None
    opened_here = False
    is_field_file = isinstance(file_field, FieldFile)
    file_obj = None

    try:
        if is_field_file:
            existing_file = getattr(file_field, "_file", None)
            if existing_file is None or getattr(existing_file, "closed", False):
                file_field.open("rb")
                opened_here = True
            file_obj = file_field.file
        else:
            file_obj = getattr(file_field, "file", file_field)
            if file_obj is None:
                return ""
            if getattr(file_obj, "closed", False) and hasattr(file_field, "open"):
                file_field.open("rb")
                file_obj = getattr(file_field, "file", file_field)
                opened_here = True

        if hasattr(file_obj, "tell"):
            try:
                pos = file_obj.tell()
            except (OSError, ValueError):
                pos = None
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        while True:
            chunk = file_obj.read(65536)
            if not chunk:
                break
            if isinstance(chunk, str):
                chunk = chunk.encode("utf-8")
            hasher.update(chunk)
        return hasher.hexdigest()
    except (OSError, ValueError):
        return ""
    finally:
        if file_obj is not None and hasattr(file_obj, "seek") and not getattr(file_obj, "closed", True):
            try:
                file_obj.seek(pos if pos is not None else 0)
            except (OSError, ValueError):
                pass
        if opened_here:
            try:
                file_field.close()
            except (OSError, ValueError):
                pass


def evidence_attachment_upload_to(instance, filename: str) -> str:
    """Partition artifact files by tenant and randomized UUID filenames."""
    ext = os.path.splitext(os.path.basename(filename or ""))[1].lower()
    return f"tenants/{instance.institution_id}/evidence/{instance.id}/{uuid.uuid4().hex}{ext}"


def evidence_revision_upload_to(instance, filename: str) -> str:
    """Store immutable revision attachment copies separately from live EvidenceArtifact."""
    ext = os.path.splitext(os.path.basename(filename or ""))[1].lower()
    return (
        f"tenants/{instance.institution_id}/evidence/{instance.evidence_id}/"
        f"revisions/v{instance.version_number}_{uuid.uuid4().hex}{ext}"
    )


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
    tags = models.JSONField(default=list, blank=True)
    academic_term = models.CharField(max_length=64, blank=True)
    course_or_project_code = models.CharField(max_length=64, blank=True)
    team_role = models.CharField(max_length=80, blank=True)
    attachment = models.FileField(
        upload_to=evidence_attachment_upload_to,
        max_length=255,
        null=True,
        blank=True,
        validators=[validate_evidence_attachment],
    )
    original_filename = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=120, blank=True)
    file_size_bytes = models.PositiveIntegerField(default=0)
    file_sha256 = models.CharField(max_length=64, blank=True, editable=False)
    sha256_fingerprint = models.CharField(max_length=64, editable=False)
    scan_status = models.CharField(max_length=24, default="pending")
    scan_engine = models.CharField(max_length=48, blank=True)
    scan_detail = models.TextField(blank=True)
    scanned_at = models.DateTimeField(null=True, blank=True)
    quarantined_at = models.DateTimeField(null=True, blank=True)
    storage_backend = models.CharField(max_length=24, default="local")
    storage_object_key = models.CharField(max_length=255, blank=True)
    version = models.PositiveIntegerField(default=1)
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
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    resubmitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "evidence_artifact"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_evidence_inst_id",
            ),
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return (
            not self.is_archived
            and self.student.is_recruiter_visible
            and self.student.status == StudentProfile.Status.ACTIVE
        )

    def clean(self) -> None:
        super().clean()
        if (
            self.student_id
            and self.institution_id
            and self.student.institution_id != self.institution_id
        ):
            raise ValidationError("EvidenceArtifact student must belong to the same institution.")

    def compute_fingerprint(self) -> str:
        raw = (
            f"{self.institution_id}|{self.user_id}|{self.kind}|"
            f"{self.title}|{self.source_url}|{self.summary}|"
            f"{self.original_filename}|{self.file_size_bytes}|{self.file_sha256}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        if self.attachment and hasattr(self.attachment, "name"):
            self.original_filename = sanitize_uploaded_filename(
                self.original_filename or self.attachment.name
            )
            try:
                self.file_size_bytes = self.attachment.size or self.file_size_bytes
            except (OSError, ValueError):
                pass
            computed = compute_file_sha256(self.attachment)
            if computed:
                self.file_sha256 = computed
        self.sha256_fingerprint = self.compute_fingerprint()
        super().save(*args, **kwargs)

    def snapshot_revision(self, *, submitted_by=None) -> "EvidenceRevision":
        """Persist an immutable snapshot of current artifact metadata and historical attachment file."""
        revision = EvidenceRevision(
            institution=self.institution,
            evidence=self,
            version_number=self.version,
            kind=self.kind,
            title=self.title,
            source_url=self.source_url,
            summary=self.summary,
            claimed_skills=list(self.claimed_skills or []),
            tags=list(self.tags or []),
            original_filename=self.original_filename,
            content_type=self.content_type,
            file_size_bytes=self.file_size_bytes,
            file_sha256=self.file_sha256,
            sha256_fingerprint=self.sha256_fingerprint,
            verification_status=self.verification_status,
            rejection_reason=self.rejection_reason,
            submitted_by=submitted_by or self.user,
        )
        if self.attachment and self.attachment.name:
            try:
                self.attachment.open("rb")
                try:
                    raw_bytes = self.attachment.read()
                finally:
                    self.attachment.close()
                copy_name = self.original_filename or os.path.basename(self.attachment.name)
                revision.attachment.save(copy_name, ContentFile(raw_bytes), save=False)
            except (OSError, ValueError):
                pass
        revision.save()
        return revision

    def __str__(self) -> str:
        return f"{self.title} ({self.verification_status})"


class EvidenceRevisionQuerySet(models.QuerySet):
    """Enforces append-only guarantees at the Django QuerySet layer."""

    def update(self, **kwargs):
        raise ValidationError("Evidence revisions are append-only and cannot be bulk-updated.")

    def delete(self):
        raise ValidationError("Evidence revisions are append-only and cannot be deleted.")


class EvidenceRevisionManager(models.Manager.from_queryset(EvidenceRevisionQuerySet)):
    """Custom manager preventing ORM bulk updates or deletions on evidence revisions."""


class EvidenceRevision(TenantScopedModel):
    """Immutable historical snapshot of an EvidenceArtifact and its attachment file."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidence = models.ForeignKey(
        EvidenceArtifact,
        on_delete=models.CASCADE,
        related_name="revisions",
    )
    version_number = models.PositiveIntegerField()
    kind = models.CharField(max_length=24, choices=EvidenceArtifact.Kind.choices)
    title = models.CharField(max_length=200)
    source_url = models.URLField(blank=True)
    summary = models.TextField()
    claimed_skills = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)
    attachment = models.FileField(
        upload_to=evidence_revision_upload_to,
        max_length=255,
        null=True,
        blank=True,
        validators=[validate_evidence_attachment],
    )
    original_filename = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=120, blank=True)
    file_size_bytes = models.PositiveIntegerField(default=0)
    file_sha256 = models.CharField(max_length=64, blank=True, editable=False)
    sha256_fingerprint = models.CharField(max_length=64, editable=False)
    scan_status = models.CharField(max_length=24, default="clean")
    storage_object_key = models.CharField(max_length=255, blank=True)
    verification_status = models.CharField(
        max_length=24,
        choices=EvidenceArtifact.VerificationStatus.choices,
    )
    rejection_reason = models.TextField(blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="submitted_evidence_revisions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = EvidenceRevisionManager()

    class Meta:
        db_table = "evidence_revision"
        ordering = ["-version_number", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["evidence", "version_number"],
                name="uniq_evidence_revision_version",
            ),
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return (
            self.evidence.is_recruiter_visible
            and self.verification_status == EvidenceArtifact.VerificationStatus.VERIFIED
        )

    def clean(self) -> None:
        super().clean()
        if (
            self.evidence_id
            and self.institution_id
            and self.evidence.institution_id != self.institution_id
        ):
            raise ValidationError("EvidenceRevision evidence must belong to the same institution.")

    def save(self, *args, **kwargs):
        if not self._state.adding and EvidenceRevision.objects.filter(pk=self.pk).exists():
            raise ValidationError("Evidence revisions are append-only and immutable.")
        self.clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Evidence revisions are append-only and cannot be deleted.")

    def __str__(self) -> str:
        return f"{self.title} [v{self.version_number}]"
