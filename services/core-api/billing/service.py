"""Billing plan bootstrapping, server-side quota enforcement, and Stripe webhook boundary."""

from __future__ import annotations

from datetime import timedelta
import hashlib
import hmac
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from students.models import StudentProfile

from .models import SubscriptionPlan, TenantSubscription, UsageEvent, UsageMeter

DEFAULT_PLANS = [
    {
        "code": "campus-starter",
        "name": "Campus Starter",
        "monthly_price_cents": 0,
        "max_students": 250,
        "max_staff": 20,
        "max_assessments_per_month": 500,
        "max_ai_calls_per_month": 1500,
        "max_storage_mb": 5120,
    },
    {
        "code": "campus-growth",
        "name": "Campus Growth",
        "monthly_price_cents": 29900,
        "max_students": 2500,
        "max_staff": 100,
        "max_assessments_per_month": 10000,
        "max_ai_calls_per_month": 25000,
        "max_storage_mb": 51200,
    },
    {
        "code": "university-enterprise",
        "name": "University Enterprise",
        "monthly_price_cents": 99900,
        "max_students": 25000,
        "max_staff": 500,
        "max_assessments_per_month": 100000,
        "max_ai_calls_per_month": 250000,
        "max_storage_mb": 512000,
    },
]


def ensure_default_plans() -> list[SubscriptionPlan]:
    plans: list[SubscriptionPlan] = []
    for p in DEFAULT_PLANS:
        obj, _ = SubscriptionPlan.objects.get_or_create(code=p["code"], defaults=p)
        plans.append(obj)
    return plans


def get_or_init_subscription(institution) -> TenantSubscription:
    ensure_default_plans()
    sub = TenantSubscription.objects.filter(institution=institution).select_related("plan").first()
    if sub is not None:
        return sub
    starter = SubscriptionPlan.objects.get(code="campus-starter")
    now = timezone.now()
    return TenantSubscription.objects.create(
        institution=institution,
        plan=starter,
        status=TenantSubscription.Status.TRIAL,
        current_period_start=now,
        current_period_end=now + timedelta(days=30),
    )


def get_current_usage_meter(institution) -> UsageMeter:
    ym = timezone.now().strftime("%Y-%m")
    meter, _ = UsageMeter.objects.get_or_create(institution=institution, period_ym=ym)
    live_students = StudentProfile.objects.filter(institution=institution).count()
    if meter.students_count != live_students:
        meter.students_count = live_students
        meter.save(update_fields=["students_count", "updated_at"])
    return meter


def check_quota(institution, metric: str, increment: int = 1) -> tuple[bool, dict[str, Any]]:
    sub = get_or_init_subscription(institution)
    meter = get_current_usage_meter(institution)
    plan = sub.plan

    limits = {
        "students": (meter.students_count, plan.max_students),
        "assessments": (meter.assessments_count, plan.max_assessments_per_month),
        "ai_calls": (meter.ai_calls_count, plan.max_ai_calls_per_month),
        "storage_bytes": (meter.storage_bytes, plan.max_storage_mb * 1024 * 1024),
    }
    current, limit = limits.get(metric, (0, 10**9))
    now = timezone.now()
    is_expired = bool(sub.current_period_end and now > sub.current_period_end)
    status_ok = (
        sub.status
        in {
            TenantSubscription.Status.TRIAL,
            TenantSubscription.Status.ACTIVE,
        }
        and not is_expired
    )
    within_limit = (current + max(0, increment)) <= limit
    allowed = status_ok and within_limit
    reason = ""
    if is_expired:
        reason = "Institution subscription period has expired; renew subscription to resume write operations."
    elif not status_ok:
        reason = f"Institution subscription is {sub.status}; upgrade or settle billing to resume write operations."
    elif not within_limit:
        reason = f"Monthly/plan quota exceeded for '{metric}' ({current}/{limit} on plan '{plan.code}')."
    return allowed, {
        "metric": metric,
        "current": current,
        "limit": limit,
        "plan": plan.code,
        "subscription_status": sub.status,
        "expired": is_expired,
        "reason": reason,
    }


def record_usage(institution, metric: str, delta: int = 1, reference_id: str = "") -> UsageMeter:
    with transaction.atomic():
        meter = get_current_usage_meter(institution)
        if metric == "assessments":
            meter.assessments_count = max(0, meter.assessments_count + delta)
            meter.save(update_fields=["assessments_count", "updated_at"])
        elif metric == "ai_calls":
            meter.ai_calls_count = max(0, meter.ai_calls_count + delta)
            meter.save(update_fields=["ai_calls_count", "updated_at"])
        elif metric == "storage_bytes":
            meter.storage_bytes = max(0, meter.storage_bytes + delta)
            meter.save(update_fields=["storage_bytes", "updated_at"])
        UsageEvent.objects.create(
            institution=institution, metric=metric, delta=delta, reference_id=reference_id[:128]
        )
    return meter


def verify_stripe_webhook_signature(raw_body: bytes, sig_header: str) -> bool:
    secret = (getattr(settings, "STRIPE_WEBHOOK_SECRET", "") or "").strip()
    if not secret or not sig_header:
        return False
    parts = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
    timestamp = parts.get("t", "")
    v1_sig = parts.get("v1", "")
    if not timestamp or not v1_sig:
        return False
    signed_payload = f"{timestamp}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1_sig)
