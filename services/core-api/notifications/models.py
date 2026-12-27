import uuid

from django.conf import settings
from django.db import models

from tenants.models import TenantScopedModel


class NotificationPreference(TenantScopedModel):
    """Per-user notification delivery preferences scoped per institution."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preferences",
    )
    in_app_enabled = models.BooleanField(default=True)
    email_enabled = models.BooleanField(default=True)
    assessment_alerts = models.BooleanField(default=True)
    verification_alerts = models.BooleanField(default=True)
    interview_alerts = models.BooleanField(default=True)
    offer_alerts = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "notifications_preference"
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "user"],
                name="uniq_notif_pref_inst_user",
            ),
        ]

    def __str__(self) -> str:
        return f"Prefs({self.user_id})"


class Notification(TenantScopedModel):
    """Tenant-scoped in-app notification with idempotency and optional email delivery status."""

    class Category(models.TextChoices):
        ASSESSMENT = "assessment", "Assessment"
        VERIFICATION = "verification", "Verification"
        INTERVIEW = "interview", "Interview"
        OFFER = "offer", "Offer"
        SYSTEM = "system", "System"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(
        max_length=24,
        choices=Category.choices,
        default=Category.SYSTEM,
    )
    title = models.CharField(max_length=200)
    body = models.TextField()
    entity_type = models.CharField(max_length=64, blank=True)
    entity_id = models.CharField(max_length=64, blank=True)
    idempotency_key = models.CharField(max_length=128)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    email_status = models.CharField(max_length=32, default="not_requested")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "recipient", "idempotency_key"],
                name="uniq_notification_idempotency",
            ),
        ]

    def __str__(self) -> str:
        return f"[{self.category}] {self.title}"
