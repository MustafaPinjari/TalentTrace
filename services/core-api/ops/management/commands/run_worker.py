"""Management command to run durable background jobs with Redis wakeup + DB leasing."""

from __future__ import annotations

import time
import uuid

from django.core.management.base import BaseCommand

from ops.queue import check_redis_health, pop_from_redis_queue, run_due_jobs


class Command(BaseCommand):
    help = "Run TalentTrace background worker loop (Redis notification + PostgreSQL FOR UPDATE SKIP LOCKED)."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process currently due jobs once and exit.")
        parser.add_argument("--institution-id", default=None, help="Restrict execution to one institution UUID.")
        parser.add_argument("--limit", type=int, default=20, help="Maximum jobs to claim per batch.")
        parser.add_argument("--lease-seconds", type=int, default=120, help="Lease TTL in seconds.")
        parser.add_argument("--poll-seconds", type=float, default=2.0, help="Idle sleep seconds between polls.")

    def handle(self, *args, **options):
        worker_id = f"worker-{uuid.uuid4().hex[:12]}"
        redis_info = check_redis_health()
        self.stdout.write(
            f"Starting TalentTrace worker {worker_id} (redis={redis_info.get('mode')})"
        )

        while True:
            processed = run_due_jobs(
                institution_id=options["institution_id"],
                limit=options["limit"],
                worker_id=worker_id,
                lease_seconds=options["lease_seconds"],
            )
            if processed:
                self.stdout.write(f"Processed {len(processed)} job(s).")

            if options["once"]:
                break

            if redis_info.get("reachable"):
                pop_from_redis_queue("talenttrace:jobs", timeout=max(1, int(options["poll_seconds"])))
            else:
                time.sleep(max(0.25, float(options["poll_seconds"])))
