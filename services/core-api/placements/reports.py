"""Institutional reporting aggregations plus genuine CSV & OpenXML (.xlsx) exporters."""

from __future__ import annotations

import csv
import io
from typing import Any
from xml.sax.saxutils import escape
import zipfile

from django.db.models import Avg, Count

from assessments.models import AssessmentAttempt
from competencies.models import SkillCompetency
from students.models import StudentProfile

from .models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer


def build_csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else str(v) for v in row])
    return buf.getvalue().encode("utf-8")


def _col_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_xlsx_bytes(sheet_name: str, headers: list[str], rows: list[list[Any]]) -> bytes:
    """Produces a valid OpenXML .xlsx spreadsheet using Python's standard library zipfile."""
    all_rows = [headers, *rows]
    sheet_rows_xml: list[str] = []
    for r_idx, row in enumerate(all_rows, start=1):
        cells: list[str] = []
        for c_idx, val in enumerate(row):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cells.append(f'<c r="{ref}" t="n"><v>{val}</v></c>')
            else:
                text = escape("" if val is None else str(val))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>')
        sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    safe_title = escape(sheet_name[:31] or "Report")
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{safe_title}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return out.getvalue()


def build_institution_reports(institution_id, report_type: str = "summary") -> dict[str, Any]:
    students_qs = StudentProfile.objects.filter(institution_id=institution_id).select_related("user")
    comps_qs = SkillCompetency.objects.filter(institution_id=institution_id)
    attempts_qs = AssessmentAttempt.objects.filter(institution_id=institution_id)
    drives_qs = PlacementDrive.objects.filter(institution_id=institution_id)
    apps_qs = DriveApplication.objects.filter(institution_id=institution_id)
    interviews_qs = InterviewRound.objects.filter(institution_id=institution_id)
    offers_qs = PlacementOffer.objects.filter(institution_id=institution_id).select_related(
        "student", "student__user", "drive"
    )

    comp_breakdown = dict(
        comps_qs.values_list("verification_state").annotate(c=Count("id"))
    )
    offer_breakdown = dict(
        offers_qs.values_list("status").annotate(c=Count("id"))
    )
    interview_breakdown = dict(
        interviews_qs.values_list("status").annotate(c=Count("id"))
    )
    avg_score = attempts_qs.aggregate(avg=Avg("score"))["avg"] or 0

    # Demand vs Verified Supply skill gap overview
    demand_counts: dict[str, int] = {}
    for drive in drives_qs:
        for sk in drive.required_skills or []:
            key = str(sk).strip()
            if key:
                demand_counts[key] = demand_counts.get(key, 0) + 1
    verified_counts: dict[str, int] = {}
    for sk in comps_qs.filter(
        verification_state__in=[
            SkillCompetency.VerificationState.VERIFIED,
            SkillCompetency.VerificationState.ASSESSED,
        ]
    ).values_list("skill_name", flat=True):
        verified_counts[sk] = verified_counts.get(sk, 0) + 1

    skill_gaps = [
        {
            "skill": skill,
            "drive_demand": demand,
            "verified_students": verified_counts.get(skill, 0),
        }
        for skill, demand in sorted(demand_counts.items(), key=lambda x: -x[1])
    ]

    summary = {
        "students_total": students_qs.count(),
        "students_placed": offers_qs.filter(status=PlacementOffer.Status.ACCEPTED)
        .values("student_id")
        .distinct()
        .count(),
        "students_consented": students_qs.filter(is_recruiter_visible=True).count(),
        "competency_states": comp_breakdown,
        "assessment_attempts": attempts_qs.count(),
        "assessment_avg_score": round(float(avg_score), 1),
        "flagged_attempts": attempts_qs.filter(integrity_status="advisory_flag").count(),
        "placement_drives": drives_qs.count(),
        "applications_total": apps_qs.count(),
        "applications_approved": apps_qs.filter(
            human_decision=DriveApplication.HumanDecision.APPROVED
        ).count(),
        "interviews_total": interviews_qs.count(),
        "interview_statuses": interview_breakdown,
        "offers_total": offers_qs.count(),
        "offer_statuses": offer_breakdown,
        "skill_gaps": skill_gaps,
    }

    if report_type == "offers":
        headers = ["Student", "Enrollment", "Company", "Role", "Compensation LPA", "Status", "Joining Date"]
        rows = [
            [
                o.student.user.get_display_name(),
                o.student.enrollment_number,
                o.drive.company_name,
                o.role_title,
                o.compensation_lpa,
                o.status,
                o.joining_date.isoformat() if o.joining_date else "",
            ]
            for o in offers_qs
        ]
    elif report_type == "interviews":
        headers = ["Student", "Company", "Round", "Stage", "Status", "Technical Score", "Recommendation"]
        rows = [
            [
                iv.student.user.get_display_name(),
                iv.drive.company_name,
                iv.round_number,
                iv.stage,
                iv.status,
                iv.technical_score if iv.technical_score is not None else "",
                iv.recommendation,
            ]
            for iv in interviews_qs.select_related("student", "student__user", "drive")
        ]
    elif report_type == "competencies":
        headers = ["Student", "Enrollment", "Skill", "Claimed", "Verified", "Confidence", "State"]
        rows = [
            [
                c.student.user.get_display_name(),
                c.student.enrollment_number,
                c.skill_name,
                c.claimed_level,
                c.verified_level,
                c.confidence_score,
                c.verification_state,
            ]
            for c in comps_qs.select_related("student", "student__user")
        ]
    elif report_type == "assessments":
        headers = ["Student", "Assessment", "Attempt #", "Score", "Plagiarism %", "Integrity", "Status"]
        rows = [
            [
                a.student.user.get_display_name(),
                a.assessment.title,
                a.attempt_number,
                a.score,
                a.plagiarism_score,
                a.integrity_status,
                a.status,
            ]
            for a in attempts_qs.select_related("student", "student__user", "assessment")
        ]
    elif report_type == "naac":
        total_stu = max(students_qs.count(), 1)
        verified_comps = comps_qs.filter(
            verification_state=SkillCompetency.VerificationState.VERIFIED
        ).count()
        total_comps = max(comps_qs.count(), 1)
        headers = ["NAAC Criterion Mapping", "Metric Value", "Evidence Basis", "Disclosure"]
        rows = [
            [
                "Criterion 5.2 - Student Progression & Placement Ratio (%)",
                round((summary["students_placed"] / total_stu) * 100, 1),
                f"{summary['students_placed']} placed of {students_qs.count()} enrolled",
                "Configurable mapping; not official NAAC certification",
            ],
            [
                "Criterion 2.6 - Verified Competency Coverage (%)",
                round((verified_comps / total_comps) * 100, 1),
                f"{verified_comps} human-approved skills of {comps_qs.count()} tracked",
                "Configurable mapping; requires TPO verification",
            ],
            [
                "Criterion 5.1 - Consented Placement Readiness (%)",
                round((summary["students_consented"] / total_stu) * 100, 1),
                f"{summary['students_consented']} recruiter-visible profiles",
                "Consent-gated student visibility",
            ],
        ]
    elif report_type == "nirf":
        comp_values = sorted(float(o.compensation_lpa) for o in offers_qs if o.compensation_lpa)
        median_lpa = comp_values[len(comp_values) // 2] if comp_values else 0.0
        headers = ["NIRF Parameter Mapping", "Measured Value", "Notes"]
        rows = [
            ["GO - Total Enrolled Students", summary["students_total"], "Active institutional roster"],
            ["GO - Students Placed (Accepted Offers)", summary["students_placed"], "Verified offer acceptance"],
            ["GO - Median Compensation (LPA)", round(median_lpa, 2), "Derived from structured PlacementOffer records"],
            ["PRC - Participating Placement Drives", summary["placement_drives"], "Institutional placement drives"],
            ["TLR - Practical Assessment Avg Score", summary["assessment_avg_score"], "Configurable mapping; not official NIRF audit"],
        ]
    else:
        headers = ["Enrollment", "Student", "Department", "CGPA", "Standing", "Recruiter Consent"]
        rows = [
            [
                s.enrollment_number,
                s.user.get_display_name(),
                s.department,
                str(s.cgpa),
                s.status,
                "Yes" if s.is_recruiter_visible else "No",
            ]
            for s in students_qs
        ]

    payload = {"summary": summary, "report_type": report_type, "headers": headers, "rows": rows}
    if report_type in {"naac", "nirf"}:
        payload["accreditation_disclaimer"] = (
            f"Configurable TalentTrace {report_type.upper()} institutional field mapping derived from internal records; "
            "requires institutional compliance sign-off before external submission."
        )
    return payload
