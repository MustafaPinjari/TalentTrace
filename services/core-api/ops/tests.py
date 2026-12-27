"""Phase 3C background queue, idempotency, dead-letter, and operational health tests."""

from datetime import timedelta
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from ops.models import BackgroundJob
from ops.queue import claim_due_jobs, enqueue_job, execute_job, run_due_jobs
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

    def test_worker_leasing_expired_lease_reclamation_and_management_command(self) -> None:
        with db_tenant_context(self.inst.id):
            stale_job = BackgroundJob.objects.create(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="stale-lease-1",
                payload={"echo": "recovered"},
                status=BackgroundJob.Status.RUNNING,
                worker_id="dead-worker-1",
                lease_expires_at=timezone.now() - timedelta(minutes=5),
                created_by=self.admin,
            )
            claimed = claim_due_jobs(self.inst.id, worker_id="live-worker-2", lease_seconds=60)
            self.assertEqual([c.id for c in claimed], [stale_job.id])
            self.assertEqual(claimed[0].worker_id, "live-worker-2")

        # Worker management command executes claimed/due jobs cleanly
        with db_tenant_context(self.inst.id):
            enqueue_job(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="cmd-due-1",
                payload={"echo": "cmd-ok"},
                created_by=self.admin,
            )
        call_command("run_worker", once=True, institution_id=str(self.inst.id))
        with db_tenant_context(self.inst.id):
            done = BackgroundJob.objects.get(institution=self.inst, idempotency_key="cmd-due-1")
            self.assertEqual(done.status, BackgroundJob.Status.SUCCEEDED)
            self.assertEqual(done.result["echo"], "cmd-ok")

    def test_multi_worker_disjoint_claiming_and_unreachable_redis_fallback(self) -> None:
        from ops.queue import check_redis_health, push_to_redis_queue

        with override_settings(REDIS_URL="redis://127.0.0.1:59999/0"):
            health = check_redis_health()
            self.assertTrue(health["configured"])
            self.assertFalse(health["reachable"])
            self.assertFalse(push_to_redis_queue("talenttrace:jobs", "job-x"))

        with db_tenant_context(self.inst.id):
            j1 = enqueue_job(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="mw-1",
                created_by=self.admin,
            )
            j2 = enqueue_job(
                institution=self.inst,
                job_type="noop_health",
                idempotency_key="mw-2",
                created_by=self.admin,
            )
            claimed_a = claim_due_jobs(self.inst.id, worker_id="worker-a", limit=1, lease_seconds=60)
            claimed_b = claim_due_jobs(self.inst.id, worker_id="worker-b", limit=5, lease_seconds=60)
            ids_a = {j.id for j in claimed_a}
            ids_b = {j.id for j in claimed_b}
            self.assertEqual(len(ids_a & ids_b), 0)
            self.assertEqual(ids_a | ids_b, {j1.id, j2.id})
            for job in claimed_a + claimed_b:
                execute_job(job)
                job.refresh_from_db()
                self.assertEqual(job.status, BackgroundJob.Status.SUCCEEDED)
