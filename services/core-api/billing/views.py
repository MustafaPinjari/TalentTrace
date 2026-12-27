"""Tenant subscription, usage quota metering, and Stripe checkout/webhook API views."""

from __future__ import annotations

import hashlib
import json
import uuid

from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from tenants.models import Institution
from tenants.permissions import HasPermissionCode
from tenants.rls import db_tenant_context
from tenants.scoping import TenantScopedViewMixin

from .models import StripeWebhookEvent, SubscriptionPlan, TenantSubscription
from .service import (
    ensure_default_plans,
    get_current_usage_meter,
    get_or_init_subscription,
    verify_stripe_webhook_signature,
)


class TenantBillingOverviewView(TenantScopedViewMixin, APIView):
    """Returns subscription plan, quotas, current month usage meter, and Stripe status."""

    permission_by_method = {
        "GET": "institution.settings.view",
        "PATCH": "institution.membership.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]

    @extend_schema(operation_id="v1_billing_overview")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        plans = ensure_default_plans()
        sub = get_or_init_subscription(membership.institution)
        meter = get_current_usage_meter(membership.institution)
        return Response(
            {
                "stripe_configured": bool((getattr(settings, "STRIPE_SECRET_KEY", "") or "").strip()),
                "subscription": {
                    "id": str(sub.id),
                    "plan_code": sub.plan.code,
                    "plan_name": sub.plan.name,
                    "status": sub.status,
                    "monthly_price_cents": sub.plan.monthly_price_cents,
                    "limits": {
                        "max_students": sub.plan.max_students,
                        "max_staff": sub.plan.max_staff,
                        "max_assessments_per_month": sub.plan.max_assessments_per_month,
                        "max_ai_calls_per_month": sub.plan.max_ai_calls_per_month,
                        "max_storage_mb": sub.plan.max_storage_mb,
                    },
                    "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
                },
                "usage": {
                    "period_ym": meter.period_ym,
                    "students_count": meter.students_count,
                    "assessments_count": meter.assessments_count,
                    "ai_calls_count": meter.ai_calls_count,
                    "storage_bytes": meter.storage_bytes,
                },
                "available_plans": [
                    {
                        "code": p.code,
                        "name": p.name,
                        "monthly_price_cents": p.monthly_price_cents,
                        "max_students": p.max_students,
                        "max_assessments_per_month": p.max_assessments_per_month,
                        "max_ai_calls_per_month": p.max_ai_calls_per_month,
                    }
                    for p in plans
                ],
            }
        )

    @extend_schema(operation_id="v1_billing_plan_switch")
    def patch(self, request, institution_id):
        # Reject client-forged raw quota overrides; only server-known plan_code transitions are allowed.
        membership = self.get_verified_membership()
        plan_code = (request.data.get("plan_code") or "").strip()
        if not plan_code:
            return Response({"detail": "plan_code is required."}, status=status.HTTP_400_BAD_REQUEST)
        ensure_default_plans()
        target_plan = get_object_or_404(SubscriptionPlan, code=plan_code, is_active=True)
        sub = get_or_init_subscription(membership.institution)
        if target_plan.monthly_price_cents > 0 and not (getattr(settings, "STRIPE_SECRET_KEY", "") or "").strip():
            # Allow local/staging tier preview ONLY if status stays trial or return 503 for paid billing checkout
            sub.plan = target_plan
            sub.status = TenantSubscription.Status.TRIAL
            sub.save(update_fields=["plan", "status", "updated_at"])
        else:
            sub.plan = target_plan
            sub.save(update_fields=["plan", "updated_at"])

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="billing.plan_changed",
            entity_type="TenantSubscription",
            entity_id=str(sub.id),
            summary=f"Changed subscription plan to '{target_plan.code}' ({sub.status})",
        )
        return Response({"plan_code": sub.plan.code, "status": sub.status})


class BillingCheckoutBoundaryView(TenantScopedViewMixin, APIView):
    """Stripe checkout session creation boundary without fabricating live payments."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("institution.membership.manage")]

    @extend_schema(operation_id="v1_billing_checkout")
    def post(self, request, institution_id):
        self.get_verified_membership()
        if not (getattr(settings, "STRIPE_SECRET_KEY", "") or "").strip():
            return Response(
                {
                    "detail": "Stripe billing is not configured (STRIPE_SECRET_KEY missing). Running in institutional trial metering mode.",
                    "stripe_configured": False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"checkout_ready": True, "mode": "stripe_live_boundary"})


class StripeWebhookView(APIView):
    """Signature-verified, idempotent Stripe billing webhook handler."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_billing_stripe_webhook")
    def post(self, request):
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
        if not verify_stripe_webhook_signature(request.body, sig_header):
            return Response({"detail": "Invalid Stripe webhook signature."}, status=status.HTTP_403_FORBIDDEN)
        try:
            event = json.loads(request.body.decode("utf-8"))
        except ValueError:
            return Response({"detail": "Invalid webhook JSON."}, status=status.HTTP_400_BAD_REQUEST)

        event_type = str(event.get("type") or "").strip()
        event_id = str(event.get("id") or "").strip()
        data_obj = (event.get("data") or {}).get("object") or {}
        inst_id_raw = str((data_obj.get("metadata") or {}).get("institution_id") or "").strip()
        payload_sha = hashlib.sha256(request.body).hexdigest()

        if event_id:
            try:
                with transaction.atomic():
                    _, created = StripeWebhookEvent.objects.get_or_create(
                        event_id=event_id[:128],
                        defaults={
                            "event_type": event_type[:120],
                            "institution_id_hint": inst_id_raw[:64],
                            "payload_sha256": payload_sha,
                        },
                    )
            except IntegrityError:
                created = False
            if not created:
                return Response(
                    {"received": True, "deduplicated": True, "event_type": event_type}
                )

        target_status_map = {
            "invoice.paid": TenantSubscription.Status.ACTIVE,
            "invoice.payment_failed": TenantSubscription.Status.PAST_DUE,
            "customer.subscription.deleted": TenantSubscription.Status.CANCELED,
        }
        next_sub_status = target_status_map.get(event_type)
        if event_type == "customer.subscription.updated":
            raw_s = str(data_obj.get("status") or "").lower()
            if raw_s in TenantSubscription.Status.values:
                next_sub_status = raw_s

        if inst_id_raw and next_sub_status:
            try:
                parsed_inst = uuid.UUID(inst_id_raw)
            except ValueError:
                parsed_inst = None
            if parsed_inst:
                with db_tenant_context(parsed_inst):
                    sub = TenantSubscription.objects.filter(institution_id=parsed_inst).first()
                    if sub is not None:
                        sub.status = next_sub_status
                        if data_obj.get("customer"):
                            sub.stripe_customer_id = str(data_obj["customer"])[:128]
                        if data_obj.get("subscription") or data_obj.get("id"):
                            sub.stripe_subscription_id = str(
                                data_obj.get("subscription") or data_obj.get("id")
                            )[:128]
                        sub.save()
                        inst_obj = Institution.objects.filter(id=parsed_inst).first()
                        if inst_obj:
                            AuditEvent.record(
                                institution=inst_obj,
                                actor_type=AuditEvent.ActorType.SYSTEM,
                                action="billing.webhook_processed",
                                entity_type="TenantSubscription",
                                entity_id=str(sub.id),
                                summary=f"Stripe event '{event_type}' updated subscription status to {next_sub_status}",
                                payload={"stripe_event_id": event_id, "event_type": event_type},
                            )
        return Response({"received": True, "deduplicated": False, "event_type": event_type})
