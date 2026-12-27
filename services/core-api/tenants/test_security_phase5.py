"""Phase 5 non-destructive Application Security & RLS regression suite."""

from django.db import connection
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase5AppSecRegressionTests(APITestCase):
    def setUp(self) -> None:
        self.inst_a = Institution.objects.create(name="AppSec Alpha", slug="appsec-a", code="ASA")
        self.inst_b = Institution.objects.create(name="AppSec Beta", slug="appsec-b", code="ASB")
        self.admin_a = User.objects.create_user(email="admin@asa.edu", password="Password!123")
        self.stu_a = User.objects.create_user(email="stu@asa.edu", password="Password!123")
        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.admin_a, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.stu_a, role=MembershipRole.STUDENT
            )

    def test_security_headers_and_cross_tenant_header_spoof_rejected(self) -> None:
        self.client.force_authenticate(user=self.stu_a)
        res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_b.id}/ops/jobs/",
            HTTP_X_INSTITUTION_ID=str(self.inst_a.id),
        )
        self.assertIn(res.status_code, {status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND})
        self.assertIn("Content-Security-Policy", res.headers)
        self.assertIn("Permissions-Policy", res.headers)
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")

    def test_phase4_tenant_tables_have_force_rls_on_postgresql(self) -> None:
        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL-only FORCE RLS catalog verification.")
        expected = {
            "integrations_github_oauth_nonce",
            "integrations_sis_connector",
            "integrations_sis_sync_run",
            "tenants_sso_provider",
            "tenants_sso_nonce",
            "notifications_device_token",
            "billing_tenant_subscription",
            "billing_usage_meter",
            "billing_usage_event",
        }
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class
                WHERE relname = ANY(%s);
                """,
                [list(expected)],
            )
            rows = {name: (rls, force) for name, rls, force in cursor.fetchall()}
        self.assertEqual(set(rows.keys()), expected)
        for tbl, (rls, force) in rows.items():
            self.assertTrue(rls, f"Missing ENABLE RLS on {tbl}")
            self.assertTrue(force, f"Missing FORCE RLS on {tbl}")
