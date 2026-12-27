"""In-process Prometheus-compatible & JSON operational metrics collector."""

from __future__ import annotations

from collections import defaultdict
import threading
import time
from typing import Any

_LOCK = threading.Lock()
_STARTED_AT = time.monotonic()
_HTTP_TOTAL = 0
_HTTP_BY_STATUS: dict[str, int] = defaultdict(int)
_LATENCY_BUCKETS_MS = [10, 25, 50, 100, 250, 500, 1000, 2500]
_LATENCY_HIST: dict[str, int] = defaultdict(int)


def record_http_request(path: str, status_code: int, duration_ms: float) -> None:
    global _HTTP_TOTAL
    status_bucket = f"{int(status_code) // 100}xx"
    with _LOCK:
        _HTTP_TOTAL += 1
        _HTTP_BY_STATUS[status_bucket] += 1
        _HTTP_BY_STATUS[str(status_code)] += 1
        for b in _LATENCY_BUCKETS_MS:
            if duration_ms <= b:
                _LATENCY_HIST[f"le_{b}ms"] += 1
        _LATENCY_HIST["le_inf"] += 1


def collect_metrics_snapshot(institution_id=None) -> dict[str, Any]:
    from assessments.models import AssessmentAttempt
    from ops.models import BackgroundJob

    with _LOCK:
        http_snapshot = {
            "total_requests": _HTTP_TOTAL,
            "by_status": dict(_HTTP_BY_STATUS),
            "latency_histogram_ms": dict(_LATENCY_HIST),
        }

    job_qs = BackgroundJob.objects.all()
    att_qs = AssessmentAttempt.objects.all()
    if institution_id is not None:
        job_qs = job_qs.filter(institution_id=institution_id)
        att_qs = att_qs.filter(institution_id=institution_id)

    return {
        "uptime_seconds": round(time.monotonic() - _STARTED_AT, 2),
        "http": http_snapshot,
        "queue_depth": {
            "queued": job_qs.filter(status=BackgroundJob.Status.QUEUED).count(),
            "running": job_qs.filter(status=BackgroundJob.Status.RUNNING).count(),
            "retrying": job_qs.filter(status=BackgroundJob.Status.RETRYING).count(),
            "dead_letter": job_qs.filter(status=BackgroundJob.Status.DEAD_LETTER).count(),
        },
        "assessments": {
            "total_attempts": att_qs.count(),
            "flagged_integrity": att_qs.filter(integrity_status="flagged").count(),
        },
    }
