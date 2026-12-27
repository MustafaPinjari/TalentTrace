"""Redis queue adapter & durable database-backed worker execution with exponential backoff and DLQ."""

from __future__ import annotations

from datetime import timedelta
import json
import logging
import socket
import urllib.parse
from typing import Any

from django.conf import settings
from django.db import IntegrityError
from django.utils import timezone

from audit.models import AuditEvent
from tenants.rls import db_tenant_context

from .models import BackgroundJob

logger = logging.getLogger("talenttrace.ops")


def check_redis_health() -> dict[str, Any]:
    """Probes Redis PING over RESP TCP when REDIS_URL is configured; honest status otherwise."""
    raw_url = (getattr(settings, "REDIS_URL", "") or "").strip()
    if not raw_url:
        return {"configured": False, "reachable": False, "mode": "unconfigured_db_fallback"}

    parsed = urllib.parse.urlparse(raw_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=1.5) as sock:
            if parsed.password:
                auth_cmd = f"*2\r\n$4\r\nAUTH\r\n${len(parsed.password)}\r\n{parsed.password}\r\n"
                sock.sendall(auth_cmd.encode("utf-8"))
                sock.recv(128)
            sock.sendall(b"*1\r\n$4\r\nPING\r\n")
            reply = sock.recv(64).decode("utf-8", errors="ignore")
            ok = "+PONG" in reply
            return {"configured": True, "reachable": ok, "mode": "redis" if ok else "redis_error"}
    except OSError as exc:
        return {"configured": True, "reachable": False, "mode": "redis_unreachable", "detail": str(exc)}


def push_to_redis_queue(queue_name: str, job_id: str) -> bool:
    """Optionally notifies Redis LPUSH list when Redis is configured and reachable."""
    raw_url = (getattr(settings, "REDIS_URL", "") or "").strip()
    if not raw_url:
        return False
    parsed = urllib.parse.urlparse(raw_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=1.5) as sock:
            if parsed.password:
                auth_cmd = f"*2\r\n$4\r\nAUTH\r\n${len(parsed.password)}\r\n{parsed.password}\r\n"
                sock.sendall(auth_cmd.encode("utf-8"))
                sock.recv(128)
            cmd = (
                f"*3\r\n$5\r\nLPUSH\r\n"
                f"${len(queue_name)}\r\n{queue_name}\r\n"
                f"${len(job_id)}\r\n{job_id}\r\n"
            )
            sock.sendall(cmd.encode("utf-8"))
            reply = sock.recv(64).decode("utf-8", errors="ignore")
            return reply.startswith(":")
    except OSError:
        return False


def enqueue_job(
    *,
    institution,
    job_type: str,
    idempotency_key: str,
    payload: dict[str, Any] | None = None,
    created_by=None,
    correlation_id: str = "",
    max_attempts: int = 3,
) -> BackgroundJob:
    """Creates an idempotent durable BackgroundJob and notifies Redis when available."""
    key = idempotency_key.strip()[:128]
    existing = BackgroundJob.objects.filter(
        institution=institution,
        idempotency_key=key,
    ).first()
    if existing:
        return existing

    try:
        job = BackgroundJob.objects.create(
            institution=institution,
            job_type=job_type[:64],
            idempotency_key=key,
            correlation_id=correlation_id[:64],
            payload=payload or {},
            created_by=created_by,
            max_attempts=max_attempts,
            next_retry_at=timezone.now(),
        )
    except IntegrityError:
        job = BackgroundJob.objects.get(institution=institution, idempotency_key=key)

    push_to_redis_queue("talenttrace:jobs", str(job.id))
    return job


def execute_job(job: BackgroundJob) -> BackgroundJob:
    """Executes one durable BackgroundJob under active tenant RLS context with backoff & DLQ."""
    now = timezone.now()
    job.status = BackgroundJob.Status.RUNNING
    job.attempts += 1
    job.started_at = now
    job.save(update_fields=["status", "attempts", "started_at", "updated_at"])

    try:
        with db_tenant_context(job.institution_id):
            result = _dispatch_job_handler(job)
            job.status = BackgroundJob.Status.SUCCEEDED
            job.result = result
            job.error_message = ""
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "result", "error_message", "completed_at", "updated_at"])
            return job
    except Exception as exc:
        logger.warning(
            "BackgroundJob failed job_id=%s type=%s attempt=%s/%s err=%s",
            job.id,
            job.job_type,
            job.attempts,
            job.max_attempts,
            exc,
        )
        job.error_message = str(exc)[:1000]
        if job.attempts >= job.max_attempts:
            job.status = BackgroundJob.Status.DEAD_LETTER
            job.completed_at = timezone.now()
            with db_tenant_context(job.institution_id):
                AuditEvent.record(
                    institution=job.institution,
                    actor=job.created_by,
                    actor_type=AuditEvent.ActorType.SYSTEM,
                    action="ops.job_dead_lettered",
                    entity_type="BackgroundJob",
                    entity_id=str(job.id),
                    summary=f"Background job {job.job_type} moved to dead-letter after {job.attempts} attempts",
                )
        else:
            backoff_seconds = 15 * (2 ** (job.attempts - 1))
            job.status = BackgroundJob.Status.RETRYING
            job.next_retry_at = timezone.now() + timedelta(seconds=backoff_seconds)
        job.save(
            update_fields=["status", "error_message", "next_retry_at", "completed_at", "updated_at"]
        )
        return job


def _dispatch_job_handler(job: BackgroundJob) -> dict[str, Any]:
    from assessments.engine import (
        dispatch_to_assessment_runner,
        evaluate_integrity_signals,
        score_attempt_deterministically,
    )
    from assessments.models import AssessmentAttempt
    from config.agent_client import call_agent_endpoint

    payload = job.payload or {}
    if job.job_type == "sandbox_dispatch":
        attempt = AssessmentAttempt.objects.select_related("assessment").get(
            id=payload["attempt_id"],
            institution_id=job.institution_id,
        )
        job_id, runner_res = dispatch_to_assessment_runner(
            attempt=attempt,
            submitted_code=attempt.submitted_code,
        )
        attempt.runner_job_id = job_id
        attempt.runner_result = runner_res
        score, breakdown = score_attempt_deterministically(
            question_snapshot=attempt.question_snapshot,
            hidden_test_snapshot=attempt.hidden_test_snapshot,
            submitted_answers=attempt.submitted_answers,
            submitted_code=attempt.submitted_code,
            runner_result=runner_res,
        )
        attempt.deterministic_score = score
        attempt.weighted_breakdown = breakdown
        attempt.score = score
        attempt.save()
        return {"runner_job_id": str(job_id), "runner_status": runner_res.get("status")}

    if job.job_type == "ast_plagiarism":
        attempt = AssessmentAttempt.objects.get(
            id=payload["attempt_id"],
            institution_id=job.institution_id,
        )
        pct, report, flags, istat = evaluate_integrity_signals(
            institution_id=job.institution_id,
            attempt=attempt,
            submitted_code=attempt.submitted_code,
            telemetry=attempt.integrity_telemetry or {},
        )
        attempt.plagiarism_score = pct
        attempt.plagiarism_signals = report
        attempt.integrity_flags = flags
        attempt.integrity_status = istat
        attempt.save()
        return {"plagiarism_score": pct, "integrity_status": istat}

    if job.job_type == "code_defense_generate":
        attempt = AssessmentAttempt.objects.select_related("assessment").get(
            id=payload["attempt_id"],
            institution_id=job.institution_id,
        )
        res = call_agent_endpoint(
            "/api/v1/orchestration/code-defense/generate",
            {
                "tenant_id": str(job.institution_id),
                "target_skill": attempt.assessment.target_skill,
                "submitted_code": attempt.submitted_code,
                "prompt_summary": attempt.assessment.prompt_spec,
            },
        )
        if res is None:
            raise RuntimeError("Agent API unavailable for code defense generation.")
        attempt.code_defense_questions = res.get("questions", [])
        attempt.save(update_fields=["code_defense_questions", "updated_at"])
        return {"defense_questions": len(attempt.code_defense_questions)}

    if job.job_type == "noop_health":
        return {"echo": payload.get("echo", "ok"), "executed_at": timezone.now().isoformat()}

    raise ValueError(f"Unsupported background job_type: {job.job_type}")


def run_due_jobs(institution_id, *, limit: int = 20) -> list[BackgroundJob]:
    """Processes queued or due retrying jobs within an explicit institution scope."""
    now = timezone.now()
    due = list(
        BackgroundJob.objects.filter(
            institution_id=institution_id,
            status__in=[BackgroundJob.Status.QUEUED, BackgroundJob.Status.RETRYING],
        ).filter(next_retry_at__lte=now)[:limit]
    )
    return [execute_job(job) for job in due]
