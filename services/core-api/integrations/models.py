import uuid

from django.conf import settings
from django.db import models

from evidence.models import EvidenceArtifact
from students.models import StudentProfile
from tenants.models import TenantScopedModel


class GitHubConnection(TenantScopedModel):
    """Per-student GitHub OAuth connection storing only encrypted bearer tokens."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="github_connections",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="github_connections",
    )
    github_user_id = models.CharField(max_length=64)
    github_login = models.CharField(max_length=120)
    avatar_url = models.URLField(blank=True)
    scope = models.CharField(max_length=255, default="read:user public_repo")
    token_encrypted = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    connected_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "integrations_github_connection"
        ordering = ["-connected_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "student"],
                name="uniq_github_conn_inst_student",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_github_conn_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"@{self.github_login} ({'active' if self.is_active else 'revoked'})"


class GitHubRepoEvidence(TenantScopedModel):
    """Advisory repository and commit verification metadata linked to an optional EvidenceArtifact."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(
        GitHubConnection,
        on_delete=models.CASCADE,
        related_name="linked_repositories",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="github_repositories",
    )
    linked_evidence = models.ForeignKey(
        EvidenceArtifact,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="github_repo_links",
    )
    repo_full_name = models.CharField(max_length=255)
    repo_url = models.URLField()
    default_branch = models.CharField(max_length=80, default="main")
    primary_language = models.CharField(max_length=80, blank=True)
    is_private = models.BooleanField(default=False)
    stars_count = models.PositiveIntegerField(default=0)
    commit_count = models.PositiveIntegerField(default=0)
    author_commit_count = models.PositiveIntegerField(default=0)
    recent_commits_summary = models.JSONField(default=list, blank=True)
    detected_signals = models.JSONField(default=list, blank=True)
    advisory_notes = models.TextField(blank=True)
    synced_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "integrations_github_repo_evidence"
        ordering = ["-synced_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "student", "repo_full_name"],
                name="uniq_github_repo_student_name",
            ),
        ]

    @property
    def is_recruiter_visible(self) -> bool:
        return self.student.is_recruiter_visible and not self.is_private

    def __str__(self) -> str:
        return f"{self.repo_full_name} ({self.student.enrollment_number})"
