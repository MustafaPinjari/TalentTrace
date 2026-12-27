from django.core.management.base import BaseCommand
import time

from ops.models import BackgroundJob
from ops.queue import execute_job
from tenants.models import Institution
from tenants.rls import db_tenant_context, db_user_context


class Command(BaseCommand):
    help = "Runs TalentTrace background worker across active institutions (with RLS context)."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process due jobs once and exit.")
        parser.add_argument("--interval", type=int, default=5, help="Poll interval seconds.")

    def handle(self, *args, **options):
        run_once = options["once"]
        interval = max(1, options["interval"])
        while True:
            with db_user_context(user_email="worker@system"):
                inst_ids = list(
                    Institution.objects.filter(is_active=True).values_list("id", flat=True)
                )
            processed = 0
            for inst_id in inst_ids:
                with db_tenant_context(inst_id):
                    due = list(
                        BackgroundJob.objects.filter(
                            institution_id=inst_id,
                            status__in=[
                                BackgroundJob.Status.QUEUED,
                                BackgroundJob.Status.RETRYING,
                            ],
                        )[:25]
                    )
                    for job in due:
                        execute_job(job)
                        processed += 1
            self.stdout.write(f"Worker pass processed {processed} job(s).")
            if run_once:
                break
            time.sleep(interval)
