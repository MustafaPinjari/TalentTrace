import json
import urllib.error
import urllib.request

from django.conf import settings
from django.db import connection
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import BackgroundJob
from .queue import check_redis_health, execute_job, run_due_jobs


class BackgroundJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = BackgroundJob
        fields = (
            "id",
            "institution",
            "job_type",
            "idempotency_key",
            "correlation_id",
            "status",
            "attempts",
            "max_attempts",
            "payload",
            "result",
            "error_message",
            "next_retry_at",
            "started_at",
            "completed_at",
            "created_at",
        )
        read_only_fields = fields


def _probe_http_health(url: str) -> dict:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            return {"reachable": True, "status_code": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return {"reachable": False, "detail": str(exc)}


class ReadinessCheckView(APIView):
    """Comprehensive readiness probe covering DB, Redis queue, Agent API, and Assessment Runner."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_health_ready")
    def get(self, request):
        db_ok = False
        rls_fn_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                db_ok = True
                if connection.vendor == "postgresql":
                    cursor.execute(
                        "SELECT 1 FROM pg_proc WHERE proname = 'talenttrace_current_tenant_id';"
                    )
                    rls_fn_ok = cursor.fetchone() is not None
                else:
                    rls_fn_ok = True
        except Exception:
            db_ok = False

        redis_info = check_redis_health()
        agent_info = _probe_http_health(f"{settings.AGENT_API_BASE_URL.rstrip('/')}/health")
        runner_info = _probe_http_health(
            f"{settings.ASSESSMENT_RUNNER_BASE_URL.rstrip('/')}/ready"
        )
        return Response(
            {
                "ready": db_ok,
                "database": {"connected": db_ok, "vendor": connection.vendor, "rls_ready": rls_fn_ok},
                "redis_queue": redis_info,
                "agent_api": agent_info,
                "assessment_runner": runner_info,
                "correlation_id": getattr(request, "correlation_id", ""),
            },
            status=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class OpsJobsStatusView(TenantScopedViewMixin, APIView):
    """Lists institution background jobs, queue depth, dead-letter count, and service health."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("ops.monitor.view")]
    serializer_class = BackgroundJobSerializer

    @extend_schema(operation_id="v1_ops_jobs_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = BackgroundJob.objects.filter(institution_id=membership.institution_id)
        counts = {
            "queued": qs.filter(status=BackgroundJob.Status.QUEUED).count(),
            "running": qs.filter(status=BackgroundJob.Status.RUNNING).count(),
            "retrying": qs.filter(status=BackgroundJob.Status.RETRYING).count(),
            "succeeded": qs.filter(status=BackgroundJob.Status.SUCCEEDED).count(),
            "dead_letter": qs.filter(status=BackgroundJob.Status.DEAD_LETTER).count(),
        }
        return Response(
            {
                "counts": counts,
                "redis_queue": check_redis_health(),
                "runner": _probe_http_health(
                    f"{settings.ASSESSMENT_RUNNER_BASE_URL.rstrip('/')}/ready"
                ),
                "jobs": self.serializer_class(qs[:50], many=True).data,
            }
        )

    @extend_schema(operation_id="v1_ops_jobs_process_due")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        processed = run_due_jobs(membership.institution_id, limit=25)
        return Response(
            {
                "processed_count": len(processed),
                "jobs": self.serializer_class(processed, many=True).data,
            }
        )


class OpsJobRetryView(TenantScopedViewMixin, APIView):
    """Re-queues or executes a failed / dead-letter background job within the verified tenant."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("ops.monitor.view")]
    serializer_class = BackgroundJobSerializer

    @extend_schema(operation_id="v1_ops_job_retry")
    def post(self, request, institution_id, job_id):
        membership = self.get_verified_membership()
        job = get_object_or_404(
            BackgroundJob,
            id=job_id,
            institution_id=membership.institution_id,
        )
        job.status = BackgroundJob.Status.QUEUED
        job.attempts = max(0, job.attempts - 1)
        job.save(update_fields=["status", "attempts", "updated_at"])
        updated = execute_job(job)
        return Response(self.serializer_class(updated).data)


class OpsMetricsView(TenantScopedViewMixin, APIView):
    """Exposes institutional telemetry, HTTP latency histograms, and queue depth metrics."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("ops.monitor.view")]

    @extend_schema(operation_id="v1_ops_metrics")
    def get(self, request, institution_id):
        from .metrics import collect_metrics_snapshot

        membership = self.get_verified_membership()
        return Response(collect_metrics_snapshot(institution_id=membership.institution_id))
