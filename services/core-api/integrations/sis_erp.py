"""Configurable SIS / ERP student-roster sync and discrepancy reconciliation."""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
import io
import json
from typing import Any
import urllib.error
import urllib.request

from django.utils import timezone

from audit.models import AuditEvent
from students.models import StudentProfile

from .crypto import decrypt_token
from .models import SISConnectorConfig, SISSyncRun


def parse_sis_csv(csv_text: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO((csv_text or "").strip()))
    rows: list[dict[str, Any]] = []
    for row in reader:
        rows.append({(k or "").strip().lower(): (v or "").strip() for k, v in row.items()})
    return rows


def fetch_sis_rest_records(config: SISConnectorConfig) -> list[dict[str, Any]]:
    url = (config.base_url or "").strip()
    if not url:
        raise ValueError("SIS REST endpoint URL is not configured.")
    req = urllib.request.Request(url, method="GET")
    req.add_header("Accept", "application/json")
    if config.auth_token_encrypted:
        token = decrypt_token(config.auth_token_encrypted)
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"SIS REST fetch failed: {exc}") from exc
    if isinstance(data, dict) and isinstance(data.get("students"), list):
        return list(data["students"])
    if isinstance(data, list):
        return list(data)
    raise ValueError("SIS REST response must be a JSON array or {'students': [...]}.")


def reconcile_sis_records(
    *,
    institution,
    actor,
    connector: SISConnectorConfig | None,
    records: list[dict[str, Any]],
    apply_updates: bool = False,
) -> SISSyncRun:
    """Reconciles SIS/ERP student records against TalentTrace StudentProfiles and flags discrepancies."""
    discrepancies: list[dict[str, Any]] = []
    matched = 0
    updated = 0

    existing_by_enroll = {
        sp.enrollment_number.strip().upper(): sp
        for sp in StudentProfile.objects.filter(institution=institution).select_related("user")
    }

    for idx, rec in enumerate(records):
        enroll = str(rec.get("enrollment_number") or rec.get("roll_number") or "").strip().upper()
        if not enroll:
            discrepancies.append({"row": idx + 1, "issue": "missing_enrollment_number"})
            continue

        profile = existing_by_enroll.get(enroll)
        if profile is None:
            discrepancies.append(
                {
                    "enrollment_number": enroll,
                    "issue": "missing_in_talenttrace",
                    "sis_department": rec.get("department", ""),
                }
            )
            continue

        matched += 1
        sis_dept = str(rec.get("department") or "").strip()
        sis_cgpa_raw = rec.get("cgpa")
        row_diffs: list[str] = []
        changed_fields: list[str] = []

        if sis_dept and sis_dept != profile.department:
            row_diffs.append(f"department: TT='{profile.department}' vs SIS='{sis_dept}'")
            if apply_updates:
                profile.department = sis_dept
                changed_fields.append("department")

        if sis_cgpa_raw not in (None, ""):
            try:
                sis_cgpa = Decimal(str(sis_cgpa_raw)).quantize(Decimal("0.01"))
                if sis_cgpa != profile.cgpa:
                    row_diffs.append(f"cgpa: TT={profile.cgpa} vs SIS={sis_cgpa}")
                    if apply_updates:
                        profile.cgpa = sis_cgpa
                        changed_fields.append("cgpa")
            except InvalidOperation:
                row_diffs.append(f"invalid_sis_cgpa: '{sis_cgpa_raw}'")

        if changed_fields:
            profile.save(update_fields=[*changed_fields, "updated_at"])
            updated += 1

        if row_diffs:
            discrepancies.append(
                {
                    "enrollment_number": enroll,
                    "issue": "field_mismatch",
                    "details": row_diffs,
                    "applied": bool(apply_updates and changed_fields),
                }
            )

    run = SISSyncRun.objects.create(
        institution=institution,
        connector=connector,
        initiated_by=actor,
        status=SISSyncRun.Status.COMPLETED if not discrepancies else SISSyncRun.Status.WITH_DISCREPANCIES,
        records_received=len(records),
        records_matched=matched,
        records_updated=updated,
        discrepancies=discrepancies[:100],
        summary={
            "apply_updates": apply_updates,
            "matched": matched,
            "updated": updated,
            "discrepancy_count": len(discrepancies),
        },
    )
    if connector is not None:
        connector.last_synced_at = timezone.now()
        connector.save(update_fields=["last_synced_at", "updated_at"])

    AuditEvent.record(
        institution=institution,
        actor=actor,
        action="sis.reconciled",
        entity_type="SISSyncRun",
        entity_id=str(run.id),
        summary=f"Reconciled {len(records)} SIS records ({matched} matched, {len(discrepancies)} discrepancies)",
        payload=run.summary,
    )
    return run
