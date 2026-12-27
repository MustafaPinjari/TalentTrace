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
    pr_count = models.PositiveIntegerField(default=0)
    merged_pr_count = models.PositiveIntegerField(default=0)
    recent_commits_summary = models.JSONField(default=list, blank=True)
    recent_prs_summary = models.JSONField(default=list, blank=True)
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


class GitHubOAuthNonce(TenantScopedModel):
    """Single-use state nonce ledger enforcing GitHub OAuth replay protection."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="github_oauth_nonces",
    )
    nonce_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "integrations_github_oauth_nonce"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"OAuthNonce({self.user_id}, consumed={self.consumed_at is not None})"


class SISConnectorConfig(TenantScopedModel):
    """Institution-scoped REST or CSV SIS/ERP academic connector configuration."""

    class ConnectorType(models.TextChoices):
        CSV_BATCH = "csv_batch", "CSV Roster Sync"
        REST_JSON = "rest_json", "REST JSON API"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, default="Institutional SIS")
    connector_type = models.CharField(
        max_length=24, choices=ConnectorType.choices, default=ConnectorType.CSV_BATCH
    )
    base_url = models.URLField(blank=True)
    auth_token_encrypted = models.TextField(blank=True)
    auto_reconcile = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "integrations_sis_connector"
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_sis_connector_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} [{self.connector_type}]"


class SISSyncRun(TenantScopedModel):
    """Auditable reconciliation run comparing external SIS data against StudentProfiles."""

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        WITH_DISCREPANCIES = "with_discrepancies", "Completed with Discrepancies"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(
        SISConnectorConfig,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sync_runs",
    )
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sis_sync_runs",
    )
    status = models.CharField(max_length=28, choices=Status.choices, default=Status.COMPLETED)
    records_received = models.PositiveIntegerField(default=0)
    records_matched = models.PositiveIntegerField(default=0)
    records_updated = models.PositiveIntegerField(default=0)
    discrepancies = models.JSONField(default=list, blank=True)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "integrations_sis_sync_run"
        ordering = ["-created_at"]
