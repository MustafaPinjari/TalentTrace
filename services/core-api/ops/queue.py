"""Redis queue adapter & durable database-backed worker execution with leasing, backoff, and DLQ."""

from __future__ import annotations

from datetime import timedelta
import json
import logging
import os
import socket
import urllib.parse
from typing import Any

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.utils import timezone

from audit.models import AuditEvent
from tenants.rls import db_tenant_context

from .models import BackgroundJob

logger = logging.getLogger("talenttrace.ops")


def _log_job_event(event: str, job: BackgroundJob, **extra: Any) -> None:
    payload = {
        "event": event,
        "job_id": str(job.id),
        "job_type": job.job_type,
        "institution_id": str(job.institution_id),
        "status": job.status,
        "attempts": job.attempts,
        "worker_id": job.worker_id,
        "correlation_id": job.correlation_id,
        **extra,
    }
    logger.info(json.dumps(payload, default=str))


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


def pop_from_redis_queue(queue_name: str = "talenttrace:jobs", timeout: int = 1) -> str | None:
    """Pops one job UUID hint from Redis RPOP/BRPOP when reachable; returns None on fallback."""
    raw_url = (getattr(settings, "REDIS_URL", "") or "").strip()
    if not raw_url:
        return None
    parsed = urllib.parse.urlparse(raw_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=max(2, timeout + 1)) as sock:
            if parsed.password:
                auth_cmd = f"*2\r\n$4\r\nAUTH\r\n${len(parsed.password)}\r\n{parsed.password}\r\n"
                sock.sendall(auth_cmd.encode("utf-8"))
                sock.recv(128)
            t_str = str(max(1, int(timeout)))
            cmd = (
                f"*3\r\n$5\r\nBRPOP\r\n"
                f"${len(queue_name)}\r\n{queue_name}\r\n"
                f"${len(t_str)}\r\n{t_str}\r\n"
            )
            sock.sendall(cmd.encode("utf-8"))
            reply = sock.recv(512).decode("utf-8", errors="ignore")
            lines = [line.strip() for line in reply.splitlines() if line.strip()]
            # RESP array for BRPOP: *2, $len, key, $len, value
            if len(lines) >= 5 and lines[0] == "*2":
                return lines[4]
            return None
    except OSError:
        return None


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

    _log_job_event("job_enqueued", job)
    push_to_redis_queue("talenttrace:jobs", str(job.id))
    return job


def _claim_due_jobs_for_institution(
    inst_id,
    *,
    effective_worker: str,
    lease_seconds: int,
    limit: int,
) -> list[BackgroundJob]:
    now = timezone.now()
    lease_until = now + timedelta(seconds=max(10, int(lease_seconds)))
    due_filter = Q(
        status__in=[BackgroundJob.Status.QUEUED, BackgroundJob.Status.RETRYING],
        next_retry_at__lte=now,
    ) | Q(
        status=BackgroundJob.Status.RUNNING,
        lease_expires_at__isnull=False,
        lease_expires_at__lt=now,
    )

    with db_tenant_context(inst_id):
        with transaction.atomic():
            qs = BackgroundJob.objects.filter(institution_id=inst_id).filter(due_filter).order_by(
                "next_retry_at", "created_at"
            )
            if connection.vendor == "postgresql":
                qs = qs.select_for_update(skip_locked=True)

            jobs = list(qs[:limit])
            claimed: list[BackgroundJob] = []
            for job in jobs:
                job.status = BackgroundJob.Status.RUNNING
                job.worker_id = effective_worker
                job.lease_expires_at = lease_until
                job.attempts += 1
                job.started_at = now
                job.save(
                    update_fields=[
                        "status",
                        "worker_id",
                        "lease_expires_at",
                        "attempts",
                        "started_at",
                        "updated_at",
                    ]
                )
                _log_job_event("job_claimed", job)
                claimed.append(job)
            return claimed


def claim_due_jobs(
    institution_id=None,
    *,
    worker_id: str = "",
    lease_seconds: int = 120,
    limit: int = 20,
) -> list[BackgroundJob]:
    """Atomically leases due QUEUED, RETRYING, or lease-expired RUNNING jobs inside tenant RLS context."""
    from tenants.models import Institution

    effective_worker = (worker_id or f"worker-{os.getpid()}")[:96]
    if institution_id is not None:
        return _claim_due_jobs_for_institution(
            institution_id,
            effective_worker=effective_worker,
            lease_seconds=lease_seconds,
            limit=limit,
        )

    claimed: list[BackgroundJob] = []
    remaining = max(1, int(limit))
    for inst_id in Institution.objects.filter(is_active=True).values_list("id", flat=True):
        if remaining <= 0:
            break
        batch = _claim_due_jobs_for_institution(
            inst_id,
            effective_worker=effective_worker,
            lease_seconds=lease_seconds,
            limit=remaining,
        )
        claimed.extend(batch)
        remaining -= len(batch)
    return claimed


def execute_job(job: BackgroundJob, *, already_claimed: bool = False, worker_id: str = "") -> BackgroundJob:
    """Executes one durable BackgroundJob under active tenant RLS context with backoff & DLQ."""
    now = timezone.now()
    if not already_claimed:
        job.status = BackgroundJob.Status.RUNNING
        job.worker_id = (worker_id or f"inline-{os.getpid()}")[:96]
        job.lease_expires_at = now + timedelta(seconds=120)
        job.attempts += 1
        job.started_at = now
        job.save(
            update_fields=[
                "status",
                "worker_id",
                "lease_expires_at",
                "attempts",
                "started_at",
                "updated_at",
            ]
        )

    try:
        with db_tenant_context(job.institution_id):
            result = _dispatch_job_handler(job)
            job.status = BackgroundJob.Status.SUCCEEDED
            job.result = result
            job.error_message = ""
            job.lease_expires_at = None
            job.completed_at = timezone.now()
            job.save(
                update_fields=[
                    "status",
                    "result",
                    "error_message",
                    "lease_expires_at",
                    "completed_at",
                    "updated_at",
                ]
            )
            _log_job_event("job_succeeded", job)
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
        job.lease_expires_at = None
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
            _log_job_event("job_dead_lettered", job, error=job.error_message)
        else:
            backoff_seconds = 15 * (2 ** max(0, job.attempts - 1))
            job.status = BackgroundJob.Status.RETRYING
            job.next_retry_at = timezone.now() + timedelta(seconds=backoff_seconds)
            _log_job_event("job_scheduled_retry", job, next_retry_at=job.next_retry_at.isoformat())
        job.save(
            update_fields=[
                "status",
                "error_message",
                "lease_expires_at",
                "next_retry_at",
                "completed_at",
                "updated_at",
            ]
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

    if job.job_type == "badge_evaluate":
        from badges.engine import evaluate_badges_for_student
        from students.models import StudentProfile

        student = StudentProfile.objects.get(
            id=payload["student_id"],
            institution_id=job.institution_id,
        )
        newly_unlocked = evaluate_badges_for_student(
            institution=job.institution,
            student=student,
        )
        return {"newly_unlocked_count": len(newly_unlocked)}

    if job.job_type == "send_email":
        from notifications.service import send_templated_email

        return send_templated_email(
            recipient_email=payload["recipient_email"],
            subject=payload["subject"],
            template_key=payload.get("template_key", "notification"),
            context=payload.get("context", {}),
            notification_id=payload.get("notification_id"),
            institution_id=job.institution_id,
        )

    if job.job_type == "github_sync":
        from integrations.crypto import decrypt_token
        from integrations.github_client import fetch_repo_commit_signals
        from integrations.models import GitHubConnection, GitHubRepoEvidence

        repo_ev = GitHubRepoEvidence.objects.select_related("connection").get(
            id=payload["repo_evidence_id"],
            institution_id=job.institution_id,
        )
        conn = repo_ev.connection
        if not conn.is_active or not conn.token_encrypted:
            raise RuntimeError("GitHub connection is no longer active for background sync.")
        token = decrypt_token(conn.token_encrypted)
        signals = fetch_repo_commit_signals(token, repo_ev.repo_full_name, conn.github_login)
        repo_ev.stars_count = signals["stars_count"]
        repo_ev.commit_count = signals["commit_count"]
        repo_ev.author_commit_count = signals["author_commit_count"]
        repo_ev.pr_count = signals.get("pr_count", 0)
        repo_ev.merged_pr_count = signals.get("merged_pr_count", 0)
        repo_ev.recent_commits_summary = signals["recent_commits_summary"]
        repo_ev.recent_prs_summary = signals.get("recent_prs_summary", [])
        repo_ev.detected_signals = signals["detected_signals"]
        repo_ev.advisory_notes = signals["advisory_notes"]
        repo_ev.save()
        return {"repo_full_name": repo_ev.repo_full_name, "commit_count": repo_ev.commit_count, "pr_count": repo_ev.pr_count}

    if job.job_type == "scan_evidence":
        from evidence.malware import scan_evidence_artifact_or_revision
        from evidence.models import EvidenceArtifact

        artifact = EvidenceArtifact.objects.get(
            id=payload["artifact_id"],
            institution_id=job.institution_id,
        )
        scan_res = scan_evidence_artifact_or_revision(artifact)
        return scan_res

    if job.job_type == "generate_report":
        from placements.reports import build_institution_reports

        report = build_institution_reports(job.institution_id, payload.get("report_type", "summary"))
        return {"summary_keys": sorted(report["summary"].keys()), "generated_at": timezone.now().isoformat()}

    if job.job_type == "noop_health":
        return {"echo": payload.get("echo", "ok"), "executed_at": timezone.now().isoformat()}

    raise ValueError(f"Unsupported background job_type: {job.job_type}")


def run_due_jobs(
    institution_id=None,
    *,
    limit: int = 20,
    worker_id: str = "",
    lease_seconds: int = 120,
) -> list[BackgroundJob]:
    """Atomically claims and executes due jobs inside explicit institution RLS contexts."""
    claimed = claim_due_jobs(
        institution_id=institution_id,
        worker_id=worker_id,
        lease_seconds=lease_seconds,
        limit=limit,
    )
    return [execute_job(job, already_claimed=True, worker_id=job.worker_id) for job in claimed]
