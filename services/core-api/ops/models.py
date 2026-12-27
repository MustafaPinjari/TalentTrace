import uuid

from django.conf import settings
from django.db import models

from tenants.models import TenantScopedModel


class BackgroundJob(TenantScopedModel):
    """Durable, idempotent background task record supporting retries and dead-letter states."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        RETRYING = "retrying", "Retrying"
        SUCCEEDED = "succeeded", "Succeeded"
        DEAD_LETTER = "dead_letter", "Dead Letter"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_type = models.CharField(max_length=64)
    idempotency_key = models.CharField(max_length=128)
    correlation_id = models.CharField(max_length=64, blank=True)
    worker_id = models.CharField(max_length=96, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.QUEUED)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=3)
    payload = models.JSONField(default=dict, blank=True)
    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="queued_background_jobs",
    )
    next_retry_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ops_background_job"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "idempotency_key"],
                name="uniq_ops_job_idempotency",
            ),
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_ops_job_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"[{self.job_type}:{self.status}] {self.id}"
