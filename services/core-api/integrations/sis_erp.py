"""Configurable SIS / ERP CSV, XLSX, and REST student-roster sync and discrepancy reconciliation."""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
import io
import json
from typing import Any
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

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


def _col_index_from_ref(ref: str) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def parse_sis_xlsx(raw_bytes: bytes) -> list[dict[str, Any]]:
    """Parses the first worksheet of an OpenXML .xlsx workbook using Python stdlib zipfile + XML."""
    ns = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_raw = zf.read("xl/sharedStrings.xml").decode("utf-8", errors="replace")
            if "<!DOCTYPE" not in ss_raw.upper() and "<!ENTITY" not in ss_raw.upper():
                ss_root = ET.fromstring(ss_raw)
                for si in ss_root.findall(".//main:si", ns):
                    shared_strings.append("".join((t.text or "") for t in si.findall(".//main:t", ns)))

        sheet_candidates = sorted(
            n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")
        )
        if not sheet_candidates:
            return []
        sheet_raw = zf.read(sheet_candidates[0]).decode("utf-8", errors="replace")
        if "<!DOCTYPE" in sheet_raw.upper() or "<!ENTITY" in sheet_raw.upper():
            raise ValueError("Unsafe XML DTD/ENTITY declarations in XLSX upload.")

    root = ET.fromstring(sheet_raw)
    parsed_rows: list[list[str]] = []
    for row_el in root.findall(".//main:sheetData/main:row", ns):
        row_cells: dict[int, str] = {}
        max_col = -1
        for cell in row_el.findall("main:c", ns):
            ref = cell.attrib.get("r", "")
            col_idx = _col_index_from_ref(ref) if ref else (max_col + 1)
            max_col = max(max_col, col_idx)
            c_type = cell.attrib.get("t", "")
            val_text = ""
            if c_type == "inlineStr":
                t_el = cell.find(".//main:t", ns)
                val_text = (t_el.text or "") if t_el is not None else ""
            else:
                v_el = cell.find("main:v", ns)
                raw_v = (v_el.text or "") if v_el is not None else ""
                if c_type == "s" and raw_v.isdigit() and int(raw_v) < len(shared_strings):
                    val_text = shared_strings[int(raw_v)]
                else:
                    val_text = raw_v
            row_cells[col_idx] = val_text.strip()
        if row_cells:
            width = max(row_cells.keys()) + 1
            parsed_rows.append([row_cells.get(i, "") for i in range(width)])

    if not parsed_rows:
        return []
    headers = [h.strip().lower() for h in parsed_rows[0]]
    out: list[dict[str, Any]] = []
    for values in parsed_rows[1:]:
        if not any(values):
            continue
        item = {headers[i]: (values[i] if i < len(values) else "") for i in range(len(headers)) if headers[i]}
        if item:
            out.append(item)
    return out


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
    """Reconciles SIS/ERP student records against TalentTrace StudentProfiles with duplicate detection."""
    discrepancies: list[dict[str, Any]] = []
    matched = 0
    updated = 0
    seen_enrolls: set[str] = set()

    existing_by_enroll = {
        sp.enrollment_number.strip().upper(): sp
        for sp in StudentProfile.objects.filter(institution=institution).select_related("user")
    }

    for idx, rec in enumerate(records):
        enroll = str(rec.get("enrollment_number") or rec.get("roll_number") or "").strip().upper()
        if not enroll:
            discrepancies.append({"row": idx + 1, "issue": "missing_enrollment_number"})
            continue

        if enroll in seen_enrolls:
            discrepancies.append({"row": idx + 1, "enrollment_number": enroll, "issue": "duplicate_in_batch"})
            continue
        seen_enrolls.add(enroll)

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
        sis_grad_raw = rec.get("graduation_year")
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

        if sis_grad_raw not in (None, ""):
            try:
                sis_grad = int(str(sis_grad_raw))
                if sis_grad != profile.graduation_year:
                    row_diffs.append(f"graduation_year: TT={profile.graduation_year} vs SIS={sis_grad}")
                    if apply_updates:
                        profile.graduation_year = sis_grad
                        changed_fields.append("graduation_year")
            except ValueError:
                row_diffs.append(f"invalid_graduation_year: '{sis_grad_raw}'")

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
