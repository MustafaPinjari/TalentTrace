"""Multi-tenant subscription plans, seat/quota limits, and server-side usage metering."""

from __future__ import annotations

import uuid

from django.db import models

from tenants.models import TenantScopedModel


class SubscriptionPlan(models.Model):
    """Global platform subscription tier catalog."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.SlugField(max_length=48, unique=True)
    name = models.CharField(max_length=120)
    monthly_price_cents = models.PositiveIntegerField(default=0)
    max_students = models.PositiveIntegerField(default=100)
    max_staff = models.PositiveIntegerField(default=15)
    max_assessments_per_month = models.PositiveIntegerField(default=500)
    max_ai_calls_per_month = models.PositiveIntegerField(default=1000)
    max_storage_mb = models.PositiveIntegerField(default=2048)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "billing_plan"
        ordering = ["monthly_price_cents", "code"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class TenantSubscription(TenantScopedModel):
    """Authoritative institution subscription record enforced server-side."""

    class Status(models.TextChoices):
        TRIAL = "trial", "Trial"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past Due"
        CANCELED = "canceled", "Canceled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.TRIAL)
    stripe_customer_id = models.CharField(max_length=128, blank=True)
    stripe_subscription_id = models.CharField(max_length=128, blank=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "billing_tenant_subscription"
        constraints = [
            models.UniqueConstraint(fields=["institution"], name="uniq_billing_sub_inst"),
        ]


class UsageMeter(TenantScopedModel):
    """Monthly tenant consumption counters for students, assessments, AI calls, and storage."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    period_ym = models.CharField(max_length=7)  # YYYY-MM
    students_count = models.PositiveIntegerField(default=0)
    assessments_count = models.PositiveIntegerField(default=0)
    ai_calls_count = models.PositiveIntegerField(default=0)
    storage_bytes = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "billing_usage_meter"
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "period_ym"], name="uniq_billing_meter_inst_period"
            ),
        ]


class UsageEvent(TenantScopedModel):
    """Auditable usage increment log."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric = models.CharField(max_length=32)
    delta = models.IntegerField(default=1)
    reference_id = models.CharField(max_length=128, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "billing_usage_event"
        ordering = ["-created_at"]


class StripeWebhookEvent(models.Model):
    """Global idempotency ledger preventing duplicate Stripe webhook processing."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_id = models.CharField(max_length=128, unique=True)
    event_type = models.CharField(max_length=120)
    institution_id_hint = models.CharField(max_length=64, blank=True)
    payload_sha256 = models.CharField(max_length=64)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "billing_stripe_webhook_event"
        ordering = ["-processed_at"]
