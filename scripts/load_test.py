"""Repeatable multi-role benchmark & PostgreSQL RLS EXPLAIN ANALYZE script for TalentTrace."""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import statistics
import sys
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_DIR = REPO_ROOT / "services" / "core-api"
sys.path.insert(0, str(CORE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import close_old_connections, connection  # noqa: E402
from django.test.client import Client  # noqa: E402

from badges.engine import ensure_badge_catalog  # noqa: E402
from tenants.models import Institution, InstitutionMembership  # noqa: E402
from tenants.rls import db_tenant_context  # noqa: E402


def percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def run_benchmark(workers: int = 8, rounds_per_worker: int = 4) -> dict:
    if "testserver" not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, "testserver"]

    inst = Institution.objects.first()
    if inst is None:
        raise RuntimeError("No seeded institution found. Run manage.py seed_demo first.")

    with db_tenant_context(inst.id):
        memberships = list(
            InstitutionMembership.objects.active()
            .filter(institution=inst)
            .select_related("user")
        )
    by_role = {m.role: m.user for m in memberships}
    student_user = by_role.get("student")
    tpo_user = by_role.get("tp_officer")
    admin_user = by_role.get("university_admin")

    scenarios: list[tuple[str, str, object | None]] = [
        ("health", "/api/v1/health/", None),
        ("ready", "/api/v1/health/ready/", None),
        ("student_dashboard", f"/api/v1/tenants/institutions/{inst.id}/dashboard/", student_user),
        ("student_evidence", f"/api/v1/tenants/institutions/{inst.id}/evidence/", student_user),
        ("student_competencies", f"/api/v1/tenants/institutions/{inst.id}/competencies/", student_user),
        ("student_assignments", f"/api/v1/tenants/institutions/{inst.id}/assessments/assignments/", student_user),
        ("student_drives", f"/api/v1/tenants/institutions/{inst.id}/placements/drives/", student_user),
        ("student_badges", f"/api/v1/tenants/institutions/{inst.id}/badges/?scope=all", student_user),
        ("tpo_students_dir", f"/api/v1/tenants/institutions/{inst.id}/students/", tpo_user),
        ("tpo_reports", f"/api/v1/tenants/institutions/{inst.id}/placements/reports/?type=summary", tpo_user),
        ("admin_audit", f"/api/v1/tenants/institutions/{inst.id}/audit/", admin_user),
        ("admin_ops_jobs", f"/api/v1/tenants/institutions/{inst.id}/ops/jobs/", admin_user),
    ]
    scenarios = [(label, path, usr) for label, path, usr in scenarios if usr is not None or path.startswith("/api/v1/health")]

    latencies_by_endpoint: dict[str, list[float]] = defaultdict(list)
    latencies_ms: list[float] = []
    errors = 0
    total_reqs = workers * rounds_per_worker * len(scenarios)

    def worker_fn(_worker_idx: int) -> tuple[list[tuple[str, float]], int]:
        clients: dict[str, Client] = {}
        local_samples: list[tuple[str, float]] = []
        local_err = 0
        for _ in range(rounds_per_worker):
            for label, path, usr in scenarios:
                key = str(usr.id) if usr else "anon"
                client = clients.get(key)
                if client is None:
                    client = Client()
                    if usr is not None:
                        client.force_login(usr)
                    clients[key] = client
                t0 = time.perf_counter()
                try:
                    resp = client.get(path)
                    if resp.status_code >= 400:
                        local_err += 1
                except Exception:
                    local_err += 1
                local_samples.append((label, (time.perf_counter() - t0) * 1000.0))
        close_old_connections()
        return local_samples, local_err

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for samples, local_err in pool.map(worker_fn, range(workers)):
            for label, val in samples:
                latencies_by_endpoint[label].append(val)
                latencies_ms.append(val)
            errors += local_err
    total_sec = max(time.perf_counter() - t_start, 0.001)
    sorted_lat = sorted(latencies_ms)

    pg_plans: list[dict] = []
    pg_connections = None
    if connection.vendor == "postgresql":
        with db_tenant_context(inst.id):
            ensure_badge_catalog(inst)
            with connection.cursor() as cursor:
                for label, sql, params in [
                    (
                        "badges_definition_rls",
                        "EXPLAIN (ANALYZE, FORMAT JSON) SELECT id, slug, name FROM badges_definition WHERE institution_id = %s LIMIT 25;",
                        [str(inst.id)],
                    ),
                    (
                        "students_profile_rls",
                        "EXPLAIN (ANALYZE, FORMAT JSON) SELECT id, enrollment_number, cgpa FROM students_profile WHERE institution_id = %s LIMIT 25;",
                        [str(inst.id)],
                    ),
                    (
                        "evidence_artifact_rls",
                        "EXPLAIN (ANALYZE, FORMAT JSON) SELECT id, title, verification_status FROM evidence_artifact WHERE institution_id = %s LIMIT 25;",
                        [str(inst.id)],
                    ),
                ]:
                    cursor.execute(sql, params)
                    plan_json = cursor.fetchone()[0][0]
                    pg_plans.append(
                        {
                            "query": label,
                            "execution_time_ms": round(float(plan_json.get("Execution Time", 0.0)), 3),
                        }
                    )
                cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database();")
                pg_connections = int(cursor.fetchone()[0])

    return {
        "database_vendor": connection.vendor,
        "workers": workers,
        "scenarios": len(scenarios),
        "total_requests": total_reqs,
        "duration_seconds": round(total_sec, 3),
        "throughput_rps": round(total_reqs / total_sec, 2),
        "error_count": errors,
        "error_rate_pct": round((errors / max(total_reqs, 1)) * 100.0, 2),
        "latency_ms": {
            "min": round(min(sorted_lat), 2) if sorted_lat else 0.0,
            "p50": percentile(sorted_lat, 50),
            "p95": percentile(sorted_lat, 95),
            "p99": percentile(sorted_lat, 99),
            "max": round(max(sorted_lat), 2) if sorted_lat else 0.0,
            "mean": round(statistics.mean(sorted_lat), 2) if sorted_lat else 0.0,
        },
        "endpoint_p95_ms": {
            label: percentile(sorted(vals), 95) for label, vals in latencies_by_endpoint.items()
        },
        "pg_active_connections": pg_connections,
        "pg_explain_plans": pg_plans,
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
