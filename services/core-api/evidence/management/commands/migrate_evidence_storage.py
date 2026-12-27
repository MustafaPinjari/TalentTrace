"""Safe dry-run, retryable S3 migration, verification, rollback manifest, and cleanup command."""

from __future__ import annotations

import json
from pathlib import Path
import time

from django.core.management.base import BaseCommand

from evidence.models import EvidenceArtifact, EvidenceRevision
from evidence.storage import resolve_storage_backend, verify_file_sha256_matches
from tenants.models import Institution
from tenants.rls import db_tenant_context


class Command(BaseCommand):
    help = "Validate SHA-256 integrity and plan/execute evidence storage migration (supports --dry-run, retries, and rollback)."

    def add_arguments(self, parser):
        parser.add_argument("--target-backend", default="s3", choices=["local", "s3", "gcs"])
        parser.add_argument("--dry-run", action="store_true", help="Verify hashes & emit migration plan without transferring.")
        parser.add_argument("--institution-id", default=None, help="Limit to one institution UUID.")
        parser.add_argument("--max-retries", type=int, default=2, help="Upload/verify retry attempts per object.")
        parser.add_argument("--rollback-manifest", default="", help="Write JSON rollback manifest to this path.")
        parser.add_argument(
            "--delete-local-after-verify",
            action="store_true",
            help="Delete local attachments ONLY if non-dry-run upload & SHA-256 verify pass with zero failures.",
        )

    def handle(self, *args, **options):
        backend = resolve_storage_backend(options["target_backend"])
        config_status = backend.check_configuration()
        dry_run = bool(options["dry_run"])
        max_retries = max(0, int(options["max_retries"]))

        insts = Institution.objects.all()
        if options["institution_id"]:
            insts = insts.filter(id=options["institution_id"])

        report = {
            "target_backend": options["target_backend"],
            "dry_run": dry_run,
            "backend_config": config_status,
            "artifacts_checked": 0,
            "revisions_checked": 0,
            "uploaded_count": 0,
            "verified_count": 0,
            "sha256_mismatches": [],
            "missing_files": [],
            "failures": [],
            "planned_keys": [],
            "local_files_deleted": 0,
        }
        rollback_entries: list[dict[str, str]] = []

        def _migrate_record(inst_id: str, model_name: str, obj) -> None:
            file_field = obj.attachment
            try:
                ok, actual = verify_file_sha256_matches(file_field, obj.file_sha256)
            except FileNotFoundError:
                report["missing_files"].append({"model": model_name, "id": str(obj.id)})
                return

            if not ok and obj.file_sha256:
                report["sha256_mismatches"].append(
                    {"model": model_name, "id": str(obj.id), "expected": obj.file_sha256, "actual": actual}
                )
                return

            key = backend.build_object_key(inst_id, file_field.name)
            report["planned_keys"].append(key)

            if dry_run or options["target_backend"] != "s3" or not config_status.get("configured"):
                return

            with file_field.storage.open(file_field.name, "rb") as fh:
                payload = fh.read()

            last_err = ""
            for attempt in range(max_retries + 1):
                try:
                    backend.upload_object(
                        object_key=key,
                        payload_bytes=payload,
                        content_type=getattr(obj, "mime_type", "") or "application/octet-stream",
                        sha256_hex=actual,
                    )
                    report["uploaded_count"] += 1
                    remote_ok, remote_hash = backend.verify_remote_sha256(
                        object_key=key,
                        expected_sha256=actual,
                    )
                    if not remote_ok:
                        raise RuntimeError(f"Post-upload SHA-256 mismatch: expected {actual}, got {remote_hash}")
                    report["verified_count"] += 1
                    rollback_entries.append(
                        {
                            "model": model_name,
                            "id": str(obj.id),
                            "institution_id": inst_id,
                            "local_name": file_field.name,
                            "previous_storage_backend": getattr(obj, "storage_backend", "local"),
                            "previous_storage_key": getattr(obj, "storage_object_key", ""),
                            "target_key": key,
                            "sha256": actual,
                        }
                    )
                    if hasattr(obj, "storage_backend"):
                        obj.storage_backend = "s3"
                        obj.storage_object_key = key
                        obj.save(update_fields=["storage_backend", "storage_object_key", "updated_at"])
                    return
                except Exception as exc:
                    last_err = str(exc)
                    if attempt < max_retries:
                        time.sleep(0.1 * (attempt + 1))

            report["failures"].append({"model": model_name, "id": str(obj.id), "key": key, "error": last_err})

        for inst in insts:
            with db_tenant_context(inst.id):
                for art in EvidenceArtifact.objects.filter(institution=inst).exclude(attachment=""):
                    report["artifacts_checked"] += 1
                    _migrate_record(str(inst.id), "EvidenceArtifact", art)

                for rev in EvidenceRevision.objects.filter(institution=inst).exclude(attachment=""):
                    report["revisions_checked"] += 1
                    _migrate_record(str(inst.id), "EvidenceRevision", rev)

        if options["rollback_manifest"] and rollback_entries:
            Path(options["rollback_manifest"]).write_text(
                json.dumps({"entries": rollback_entries}, indent=2),
                encoding="utf-8",
            )

        if (
            options["delete_local_after_verify"]
            and not dry_run
            and config_status.get("configured")
            and not report["failures"]
            and not report["sha256_mismatches"]
            and report["verified_count"] > 0
        ):
            from django.conf import settings as django_settings

            media_root = Path(getattr(django_settings, "MEDIA_ROOT", "") or ".")
            for entry in rollback_entries:
                rel_name = entry["local_name"]
                local_path = Path(rel_name) if Path(rel_name).is_absolute() else (media_root / rel_name)
                if local_path.exists():
                    local_path.unlink()
                    report["local_files_deleted"] += 1

        report["planned_count"] = len(report["planned_keys"])
        report["planned_keys"] = report["planned_keys"][:25]
        if not dry_run and not config_status.get("configured"):
            self.stderr.write(
                "Target backend is not configured with live credentials; emitting verification report only."
            )
        self.stdout.write(json.dumps(report, indent=2))
