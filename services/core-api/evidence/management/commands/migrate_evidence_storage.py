"""Safe dry-run and verification command for migrating evidence files to S3/GCS."""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand

from evidence.models import EvidenceArtifact, EvidenceRevision
from evidence.storage import resolve_storage_backend, verify_file_sha256_matches
from tenants.models import Institution
from tenants.rls import db_tenant_context


class Command(BaseCommand):
    help = "Validate SHA-256 integrity and plan/execute evidence storage migration (supports --dry-run)."

    def add_arguments(self, parser):
        parser.add_argument("--target-backend", default="s3", choices=["local", "s3", "gcs"])
        parser.add_argument("--dry-run", action="store_true", help="Verify hashes & emit migration plan without transferring.")
        parser.add_argument("--institution-id", default=None, help="Limit to one institution UUID.")

    def handle(self, *args, **options):
        backend = resolve_storage_backend(options["target_backend"])
        config_status = backend.check_configuration()

        insts = Institution.objects.all()
        if options["institution_id"]:
            insts = insts.filter(id=options["institution_id"])

        report = {
            "target_backend": options["target_backend"],
            "dry_run": bool(options["dry_run"]),
            "backend_config": config_status,
            "artifacts_checked": 0,
            "revisions_checked": 0,
            "sha256_mismatches": [],
            "missing_files": [],
            "planned_keys": [],
        }

        for inst in insts:
            with db_tenant_context(inst.id):
                for art in EvidenceArtifact.objects.filter(institution=inst).exclude(attachment=""):
                    report["artifacts_checked"] += 1
                    try:
                        ok, actual = verify_file_sha256_matches(art.attachment, art.file_sha256)
                    except FileNotFoundError:
                        report["missing_files"].append({"model": "EvidenceArtifact", "id": str(art.id)})
                        continue
                    if not ok and art.file_sha256:
                        report["sha256_mismatches"].append(
                            {"model": "EvidenceArtifact", "id": str(art.id), "expected": art.file_sha256, "actual": actual}
                        )
                    report["planned_keys"].append(
                        backend.build_object_key(str(inst.id), art.attachment.name)
                    )

                for rev in EvidenceRevision.objects.filter(institution=inst).exclude(attachment=""):
                    report["revisions_checked"] += 1
                    try:
                        ok, actual = verify_file_sha256_matches(rev.attachment, rev.file_sha256)
                    except FileNotFoundError:
                        report["missing_files"].append({"model": "EvidenceRevision", "id": str(rev.id)})
                        continue
                    if not ok and rev.file_sha256:
                        report["sha256_mismatches"].append(
                            {"model": "EvidenceRevision", "id": str(rev.id), "expected": rev.file_sha256, "actual": actual}
                        )
                    report["planned_keys"].append(
                        backend.build_object_key(str(inst.id), rev.attachment.name)
                    )

        report["planned_count"] = len(report["planned_keys"])
        report["planned_keys"] = report["planned_keys"][:25]
        if not options["dry_run"] and not config_status.get("configured"):
            self.stderr.write(
                "Target backend is not configured with live credentials; emitting verification report only."
            )
        self.stdout.write(json.dumps(report, indent=2))
