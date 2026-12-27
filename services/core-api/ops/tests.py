"""Phase 3C background queue, idempotency, dead-letter, and operational health tests."""

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from ops.models import BackgroundJob
from ops.queue import enqueue_job, execute_job
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class OpsMonitoringAndQueueTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar Ops", slug="q-ops", code="QOPS")
        self.admin = User.objects.create_user(email="admin@qops.edu", password="Password!123")
        self.student = User.objects.create_user(email="stu@qops.edu", password="Password!123")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.admin, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.student, role=MembershipRole.STUDENT
            )

    def test_job_idempotency_dead_letter_and_readiness(self) -> None:
        ready = self.client.get("/api/v1/health/ready/")
        self.assertEqual(ready.status_code, status.HTTP_200_OK)
        self.assertTrue(ready.data["database"]["connected"])
        self.assertIn("X-Correlation-ID", ready.headers)

        with db_tenant_context(self.inst.id):
            j1 = enqueue_job(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="idem-1",
                payload={"echo": "hello"},
                created_by=self.admin,
            )
            j2 = enqueue_job(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="idem-1",
                payload={"echo": "duplicate"},
                created_by=self.admin,
            )
            self.assertEqual(j1.id, j2.id)
            done = execute_job(j1)
            self.assertEqual(done.status, BackgroundJob.Status.SUCCEEDED)

            bad = enqueue_job(
                institution=self.inst,
                job_type="unknown_type",
                idempotency_key="bad-1",
                max_attempts=1,
                created_by=self.admin,
            )
            dlq = execute_job(bad)
            self.assertEqual(dlq.status, BackgroundJob.Status.DEAD_LETTER)

        self.client.force_authenticate(user=self.student)
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/ops/jobs/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.admin)
        ops_res = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/ops/jobs/")
        self.assertEqual(ops_res.status_code, status.HTTP_200_OK)
        self.assertEqual(ops_res.data["counts"]["succeeded"], 1)
        self.assertEqual(ops_res.data["counts"]["dead_letter"], 1)
