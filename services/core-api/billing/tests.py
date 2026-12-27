"""Multi-tenant subscription plans, quota enforcement, tamper protection, and Stripe webhooks."""

from datetime import timedelta
import hashlib
import hmac
import json
import time

from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from billing.service import check_quota, record_usage
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class BillingAndQuotaTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar Bill", slug="q-bill", code="QBIL")
        self.admin = User.objects.create_user(email="admin@qbil.edu", password="Password!123")
        self.student = User.objects.create_user(email="stu@qbil.edu", password="Password!123")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.admin, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.student, role=MembershipRole.STUDENT
            )

    def test_billing_overview_quota_accounting_and_stripe_webhook_verification(self) -> None:
        self.client.force_authenticate(user=self.student)
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/billing/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.admin)
        res = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/billing/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["subscription"]["plan_code"], "campus-starter")
        self.assertFalse(res.data["stripe_configured"])

        # Attempting checkout without Stripe key returns 503 honestly
        chk = self.client.post(f"/api/v1/tenants/institutions/{self.inst.id}/billing/checkout/")
        self.assertEqual(chk.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        # Switching plan to unknown/tampered code fails 404
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst.id}/billing/",
                {"plan_code": "forged-unlimited"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        with db_tenant_context(self.inst.id):
            ok, meta = check_quota(self.inst, "assessments", increment=1)
            self.assertTrue(ok)
            self.assertEqual(meta["limit"], 500)
            record_usage(self.inst, "assessments", delta=5, reference_id="att-1")

        # Stripe webhook enforces HMAC signature verification, deduplicates event_id, and handles failures
        body_bytes = json.dumps(
            {
                "id": "evt_test_paid_1",
                "type": "invoice.paid",
                "data": {"object": {"metadata": {"institution_id": str(self.inst.id)}}},
            }
        ).encode("utf-8")
        with override_settings(STRIPE_WEBHOOK_SECRET="whsec_test_secret_123"):
            bad = self.client.post(
                "/api/v1/billing/webhooks/stripe/",
                data=body_bytes,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE="t=1,v1=invalid",
            )
            self.assertEqual(bad.status_code, status.HTTP_403_FORBIDDEN)

            ts = str(int(time.time()))
            sig = hmac.new(
                b"whsec_test_secret_123",
                f"{ts}.".encode("utf-8") + body_bytes,
                hashlib.sha256,
            ).hexdigest()
            good = self.client.post(
                "/api/v1/billing/webhooks/stripe/",
                data=body_bytes,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={ts},v1={sig}",
            )
            self.assertEqual(good.status_code, status.HTTP_200_OK)
            self.assertTrue(good.data["received"])
            self.assertFalse(good.data["deduplicated"])

            # Replay exact event ID -> deduplicated cleanly
            dup = self.client.post(
                "/api/v1/billing/webhooks/stripe/",
                data=body_bytes,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={ts},v1={sig}",
            )
            self.assertEqual(dup.status_code, status.HTTP_200_OK)
            self.assertTrue(dup.data["deduplicated"])

            # Payment failed transitions to past_due and blocks quota check cleanly
            fail_bytes = json.dumps(
                {
                    "id": "evt_test_fail_1",
                    "type": "invoice.payment_failed",
                    "data": {"object": {"metadata": {"institution_id": str(self.inst.id)}}},
                }
            ).encode("utf-8")
            sig_fail = hmac.new(
                b"whsec_test_secret_123",
                f"{ts}.".encode("utf-8") + fail_bytes,
                hashlib.sha256,
            ).hexdigest()
            fail_res = self.client.post(
                "/api/v1/billing/webhooks/stripe/",
                data=fail_bytes,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={ts},v1={sig_fail}",
            )
            self.assertEqual(fail_res.status_code, status.HTTP_200_OK)
            with db_tenant_context(self.inst.id):
                ok_after_fail, meta_after_fail = check_quota(self.inst, "assessments", increment=1)
                self.assertFalse(ok_after_fail)
                self.assertEqual(meta_after_fail["subscription_status"], "past_due")

            # Cancellation transitions to canceled
            cancel_bytes = json.dumps(
                {
                    "id": "evt_test_cancel_1",
                    "type": "customer.subscription.deleted",
                    "data": {"object": {"metadata": {"institution_id": str(self.inst.id)}}},
                }
            ).encode("utf-8")
            sig_cancel = hmac.new(
                b"whsec_test_secret_123",
                f"{ts}.".encode("utf-8") + cancel_bytes,
                hashlib.sha256,
            ).hexdigest()
            cancel_res = self.client.post(
                "/api/v1/billing/webhooks/stripe/",
                data=cancel_bytes,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={ts},v1={sig_cancel}",
            )
            self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
            with db_tenant_context(self.inst.id):
                ok_canceled, meta_canceled = check_quota(self.inst, "students", increment=1)
                self.assertFalse(ok_canceled)
                self.assertEqual(meta_canceled["subscription_status"], "canceled")

            # Active subscription past current_period_end blocks writes honestly
            from billing.models import TenantSubscription

            with db_tenant_context(self.inst.id):
                sub = TenantSubscription.objects.get(institution=self.inst)
                sub.status = TenantSubscription.Status.ACTIVE
                sub.current_period_end = timezone.now() - timedelta(days=2)
                sub.save(update_fields=["status", "current_period_end"])
                ok_expired, meta_expired = check_quota(self.inst, "assessments", increment=1)
                self.assertFalse(ok_expired)
                self.assertTrue(meta_expired["expired"])
                self.assertIn("expired", meta_expired["reason"].lower())

                sub.current_period_end = timezone.now() + timedelta(days=15)
                sub.save(update_fields=["current_period_end"])
                ok_renewed, meta_renewed = check_quota(self.inst, "assessments", increment=1)
                self.assertTrue(ok_renewed)
                self.assertFalse(meta_renewed["expired"])
