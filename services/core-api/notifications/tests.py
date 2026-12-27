"""Phase 3D notifications idempotency, preference, and read-marking tests."""

from unittest.mock import patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from notifications.models import Notification
from notifications.service import dispatch_notification
from notifications.templates import render_email_bundle
from ops.models import BackgroundJob
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class NotificationsWorkflowTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar Notif", slug="q-notif", code="QNOTIF")
        self.user = User.objects.create_user(email="stu@qnotif.edu", password="Password!123")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.user, role=MembershipRole.STUDENT
            )

    def test_idempotency_preferences_and_mark_read(self) -> None:
        with db_tenant_context(self.inst.id):
            n1 = dispatch_notification(
                institution=self.inst,
                recipient=self.user,
                category=Notification.Category.OFFER,
                title="Offer Released",
                body="Check placement offer details.",
                idempotency_key="offer-key-1",
            )
            n2 = dispatch_notification(
                institution=self.inst,
                recipient=self.user,
                category=Notification.Category.OFFER,
                title="Offer Released",
                body="Check placement offer details.",
                idempotency_key="offer-key-1",
            )
            self.assertEqual(n1.id, n2.id)
            self.assertEqual(n1.email_status, "skipped_unconfigured")

        self.client.force_authenticate(user=self.user)
        lst = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/notifications/")
        self.assertEqual(lst.status_code, status.HTTP_200_OK)
        self.assertEqual(len(lst.data), 1)

        read_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/notifications/{lst.data[0]['id']}/read/"
        )
        self.assertEqual(read_res.status_code, status.HTTP_200_OK)
        self.assertTrue(read_res.data["is_read"])

        pref_res = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst.id}/notifications/preferences/",
            {"offer_alerts": False},
            format="json",
        )
        self.assertEqual(pref_res.status_code, status.HTTP_200_OK)
        self.assertFalse(pref_res.data["offer_alerts"])

        with db_tenant_context(self.inst.id):
            skipped = dispatch_notification(
                institution=self.inst,
                recipient=self.user,
                category=Notification.Category.OFFER,
                title="Second Offer",
                body="Muted by preference",
                idempotency_key="offer-key-2",
            )
            self.assertIsNone(skipped)

    def test_templated_email_render_and_smtp_failure_enqueues_retry(self) -> None:
        plain, html = render_email_bundle(
            template_key="verification",
            title="Skill Verified",
            body="Django Specialist passed human review.",
            institution_name="Quasar Notif",
            action_url="https://talenttrace.local/verify/123",
            metadata={"Skill": "Django"},
        )
        self.assertIn("COMPETENCY & EVIDENCE", plain)
        self.assertIn("https://talenttrace.local/verify/123", html)

        with override_settings(EMAIL_HOST="smtp.example.invalid", EMAIL_PORT=587):
            with patch(
                "notifications.service.send_templated_email",
                side_effect=OSError("SMTP unreachable"),
            ):
                with db_tenant_context(self.inst.id):
                    n = dispatch_notification(
                        institution=self.inst,
                        recipient=self.user,
                        category=Notification.Category.VERIFICATION,
                        title="SMTP Fail Check",
                        body="Should enqueue retry",
                        idempotency_key="smtp-fail-1",
                    )
                    self.assertIsNotNone(n)
                    self.assertEqual(n.email_status, "smtp_error_queued_retry")
                    self.assertTrue(
                        BackgroundJob.objects.filter(
                            institution=self.inst,
                            job_type="send_email",
                            idempotency_key=f"email_retry:{n.id}",
                        ).exists()
                    )
