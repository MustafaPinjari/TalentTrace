"""Authoritative dynamic aggregation and verification service for Student Digital Identity Cards."""

from __future__ import annotations

import secrets
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from assessments.models import AssessmentAttempt
from audit.models import AuditEvent
from badges.models import StudentBadgeAward
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact

from .models import EducationRecord, StudentDigitalCredential, StudentProfile

_PROFICIENCY_PERCENT: dict[str, int] = {
    "beginner": 42,
    "intermediate": 64,
    "advanced": 84,
    "expert": 98,
}

_PROFICIENCY_LABEL: dict[str, str] = {
    "beginner": "Beginner",
    "intermediate": "Intermediate",
    "advanced": "Advanced",
    "expert": "Expert",
}


def _generate_credential_code(student: StudentProfile) -> str:
    yr = student.graduation_year or timezone.now().year
    return f"TT-{yr}-{secrets.token_hex(3).upper()}"


def ensure_student_digital_credential(
    *,
    institution,
    student: StudentProfile,
    actor=None,
) -> StudentDigitalCredential:
    """Fetches or atomically issues a cryptographically tokenized Digital ID credential."""
    existing = StudentDigitalCredential.objects.filter(
        institution=institution, student=student
    ).first()
    if existing is not None:
        return existing

    for _ in range(5):
        try:
            with transaction.atomic():
                cred = StudentDigitalCredential.objects.create(
                    institution=institution,
                    user=student.user,
                    student=student,
                    credential_code=_generate_credential_code(student),
                    status=StudentDigitalCredential.Status.ACTIVE,
                )
                AuditEvent.record(
                    institution=institution,
                    actor=actor or student.user,
                    action="digital_id.issued",
                    entity_type="StudentDigitalCredential",
                    entity_id=str(cred.id),
                    summary=f"Issued Student Digital Identity Card {cred.credential_code} for {student.enrollment_number}",
                    payload={"credential_code": cred.credential_code},
                )
                return cred
        except IntegrityError:
            existing = StudentDigitalCredential.objects.filter(
                institution=institution, student=student
            ).first()
            if existing is not None:
                return existing
    raise RuntimeError("Unable to allocate unique StudentDigitalCredential identifier.")


def resolve_credential_status(cred: StudentDigitalCredential) -> str:
    """Computes authoritative verification state without trusting client status hints."""
    now = timezone.now()
    if cred.status == StudentDigitalCredential.Status.REVOKED:
        return "revoked"
    if cred.status == StudentDigitalCredential.Status.EXPIRED or (
        cred.expires_at is not None and now > cred.expires_at
    ):
        return "expired"
    if (
        cred.status == StudentDigitalCredential.Status.PENDING
        or not cred.institution.is_active
        or cred.student.status != StudentProfile.Status.ACTIVE
        or not cred.student.identity_verified
    ):
        return "pending_verification"
    return "verified"


def _compute_real_readiness(
    *,
    verified_skills_count: int,
    verified_projects_count: int,
    scored_attempts: list[AssessmentAttempt],
    earned_badges_count: int,
) -> dict[str, Any]:
    """Computes readiness from actual assessment & verification records; never invents placeholder scores."""
    if not scored_attempts:
        return {
            "score": None,
            "status": "assessment_pending",
            "label": "Assessment Pending",
            "career_label": "Complete Practical Assessment",
            "categories": {
                "skills": min(100, verified_skills_count * 20),
                "projects": min(100, verified_projects_count * 35),
                "assessments": None,
                "achievements": min(100, earned_badges_count * 15),
            },
        }

    avg_assessment = round(
        sum(int(a.score or 0) for a in scored_attempts) / len(scored_attempts)
    )
    skills_score = min(100, verified_skills_count * 20)
    projects_score = min(100, verified_projects_count * 35)
    achievements_score = min(100, earned_badges_count * 15)

    overall = round(
        (avg_assessment * 0.40)
        + (skills_score * 0.30)
        + (projects_score * 0.15)
        + (achievements_score * 0.15)
    )
    overall = max(0, min(100, overall))
    if overall >= 80:
        career_label = "CAREER READY"
    elif overall >= 55:
        career_label = "PLACEMENT PROGRESSING"
    else:
        career_label = "BUILDING COMPETENCY"

    return {
        "score": overall,
        "status": "scored",
        "label": f"{overall}/100",
        "career_label": career_label,
        "categories": {
            "skills": skills_score,
            "projects": projects_score,
            "assessments": avg_assessment,
            "achievements": achievements_score,
        },
    }


def _compute_achievement_blocks(
    *,
    verified_evidence: list[EvidenceArtifact],
    earned_badges: list[StudentBadgeAward],
) -> list[dict[str, Any]]:
    hackathon_ev = {
        str(e.id)
        for e in verified_evidence
        if "hackathon" in f"{e.title} {e.summary} {' '.join(e.tags or [])}".lower()
    }
    hackathon_badges = {
        str(b.id)
        for b in earned_badges
        if b.badge.slug in {"hackathon-participant", "innovator", "problem-solver"}
    }
    hackathon_count = max(len(hackathon_ev), len(hackathon_badges))

    project_count = sum(
        1
        for e in verified_evidence
        if e.kind in {EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.REPOSITORY}
    )
    cert_count = sum(
        1
        for e in verified_evidence
        if e.kind == EvidenceArtifact.Kind.CERTIFICATE
    )

    leadership_ev = {
        str(e.id)
        for e in verified_evidence
        if any(
            kw in f"{e.title} {e.summary} {e.team_role} {' '.join(e.tags or [])}".lower()
            for kw in ("lead", "captain", "mentor", "president", "coordinator")
        )
    }
    leadership_badges = {
        str(b.id)
        for b in earned_badges
        if b.badge.slug in {"team-collaborator", "consistent-performer", "top-performer"}
    }
    leadership_count = len(leadership_ev) + len(leadership_badges)

    return [
        {
            "key": "hackathon_participation",
            "label": "Hackathon Participation",
            "count": hackathon_count,
            "verified": hackathon_count > 0,
        },
        {
            "key": "project_excellence",
            "label": "Project Excellence",
            "count": project_count,
            "verified": project_count > 0,
        },
        {
            "key": "verified_certifications",
            "label": "Verified Certifications",
            "count": cert_count,
            "verified": cert_count > 0,
        },
        {
            "key": "leadership_recognition",
            "label": "Leadership Recognition",
            "count": leadership_count,
            "verified": leadership_count > 0,
        },
    ]


def build_digital_id_payload(
    cred: StudentDigitalCredential,
    *,
    public_view: bool = False,
) -> dict[str, Any]:
    """Serializes the live student Digital ID card from authoritative TalentTrace models."""
    student = cred.student
    institution = cred.institution
    user = cred.user
    eff_status = resolve_credential_status(cred)
    if eff_status == "expired" and cred.status != StudentDigitalCredential.Status.EXPIRED:
        cred.status = StudentDigitalCredential.Status.EXPIRED
        cred.save(update_fields=["status", "updated_at"])

    # Terminate detailed academic/skill exposure cleanly for revoked/expired public scans
    if public_view and eff_status in {"revoked", "expired"}:
        return {
            "credential_code": cred.credential_code,
            "credential_status": eff_status,
            "revoked_at": cred.revoked_at.isoformat() if cred.revoked_at else None,
            "revocation_reason": cred.revocation_reason if eff_status == "revoked" else "",
            "expires_at": cred.expires_at.isoformat() if cred.expires_at else None,
            "issued_at": cred.issued_at.isoformat(),
            "institution_name": institution.name,
            "institution_verified": bool(institution.is_active),
            "identity_verified": False,
            "student_name": user.get_display_name(),
            "verified_competencies": [],
            "achievements": [],
            "badges": [],
            "social_links": {},
            "photo_url": None,
        }

    latest_edu = (
        EducationRecord.objects.filter(institution=institution, student=student)
        .order_by("-start_year", "-created_at")
        .first()
    )
    if latest_edu and latest_edu.degree:
        course = (
            f"{latest_edu.degree} — {latest_edu.field_of_study}"
            if latest_edu.field_of_study
            else f"{latest_edu.degree} — {student.department}"
        )
    else:
        course = student.department or "Undergraduate Program"

    if latest_edu and latest_edu.start_year:
        end_y = latest_edu.end_year or student.graduation_year
        batch = f"{latest_edu.start_year} – {end_y}"
    else:
        batch = f"Class of {student.graduation_year}"

    all_comps = list(
        SkillCompetency.objects.filter(institution=institution, student=student).order_by(
            "-confidence_score", "skill_name"
        )
    )
    verified_comps: list[dict[str, Any]] = []
    unverified_comps: list[dict[str, Any]] = []
    for comp in all_comps:
        if comp.verification_state == SkillCompetency.VerificationState.VERIFIED:
            lvl = (comp.verified_level or comp.claimed_level or "intermediate").lower()
            verified_comps.append(
                {
                    "id": str(comp.id) if not public_view else None,
                    "skill_name": comp.skill_name,
                    "category": comp.category,
                    "proficiency": lvl,
                    "proficiency_label": _PROFICIENCY_LABEL.get(lvl, lvl.title()),
                    "progress_percent": _PROFICIENCY_PERCENT.get(lvl, 64),
                    "confidence_score": comp.confidence_score,
                    "verified": True,
                }
            )
        else:
            lvl = (comp.claimed_level or "intermediate").lower()
            unverified_comps.append(
                {
                    "skill_name": comp.skill_name,
                    "proficiency_label": _PROFICIENCY_LABEL.get(lvl, lvl.title()),
                    "verification_state": comp.verification_state,
                    "verified": False,
                }
            )

    verified_evidence = list(
        EvidenceArtifact.objects.filter(
            institution=institution,
            student=student,
            verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            is_archived=False,
        )
    )
    earned_badges = list(
        StudentBadgeAward.objects.filter(
            institution=institution,
            student=student,
            status=StudentBadgeAward.Status.EARNED,
        )
        .select_related("badge")
        .order_by("-earned_at")
    )
    scored_attempts = list(
        AssessmentAttempt.objects.filter(
            institution=institution,
            student=student,
            status__in=[
                AssessmentAttempt.Status.PASSED,
                AssessmentAttempt.Status.NEEDS_WORK,
            ],
            score__isnull=False,
        )
    )

    project_ev_count = sum(
        1
        for e in verified_evidence
        if e.kind in {EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.REPOSITORY}
    )
    readiness = _compute_real_readiness(
        verified_skills_count=len(verified_comps),
        verified_projects_count=project_ev_count,
        scored_attempts=scored_attempts,
        earned_badges_count=len(earned_badges),
    )
    achievements = _compute_achievement_blocks(
        verified_evidence=verified_evidence,
        earned_badges=earned_badges,
    )

    has_photo = bool(student.profile_photo and student.profile_photo.name)
    if public_view:
        photo_url = (
            f"/api/v1/public/verify/student/{cred.public_token}/photo/?v={int(student.updated_at.timestamp())}"
            if (has_photo and cred.show_photo_publicly)
            else None
        )
    else:
        photo_url = (
            f"/api/v1/tenants/institutions/{institution.id}/students/me/photo/?v={int(student.updated_at.timestamp())}"
            if has_photo
            else None
        )

    github_handle = (student.github_username or "").strip().lstrip("@")
    github_url = f"https://github.com/{github_handle}" if github_handle else ""
    linkedin_url = (student.linkedin_url or "").strip()
    portfolio_url = (student.portfolio_url or "").strip()
    if portfolio_url and github_url and portfolio_url.rstrip("/") == github_url.rstrip("/"):
        # Avoid showing duplicate GitHub URL under Portfolio unless distinct
        portfolio_url_clean = ""
    else:
        portfolio_url_clean = portfolio_url

    social_links: dict[str, str] = {}
    if not public_view or cred.show_social_links_publicly:
        if github_url:
            social_links["github"] = github_url
        if linkedin_url:
            social_links["linkedin"] = linkedin_url
        if portfolio_url_clean:
            social_links["portfolio"] = portfolio_url_clean

    designation = (user.headline or "").strip() or (
        f"{student.department.upper()} STUDENT" if student.department else "STUDENT"
    )
    badge_items = [
        {
            "name": b.badge.name,
            "slug": b.badge.slug,
            "rarity": b.badge.rarity,
            "image_path": b.badge.image_path,
            "earned_at": b.earned_at.isoformat(),
            "verification_code": str(b.verification_code),
        }
        for b in earned_badges[:8]
    ]

    if public_view:
        masked_sid = (
            f"{student.enrollment_number[:3]}***{student.enrollment_number[-3:]}"
            if len(student.enrollment_number) > 6
            else student.enrollment_number
        )
        return {
            "credential_code": cred.credential_code,
            "credential_status": eff_status,
            "identity_verified": bool(student.identity_verified),
            "institution_verified": bool(institution.is_active),
            "issued_at": cred.issued_at.isoformat(),
            "expires_at": cred.expires_at.isoformat() if cred.expires_at else None,
            "student_name": user.get_display_name(),
            "designation": designation,
            "student_id_masked": masked_sid,
            "institution_name": institution.name,
            "course": course,
            "batch": batch,
            "photo_url": photo_url,
            "verified_competencies": [
                {k: v for k, v in item.items() if k != "id"} for item in verified_comps[:8]
            ],
            "readiness": readiness,
            "achievements": achievements,
            "badges": badge_items,
            "social_links": social_links,
        }

    return {
        "credential_code": cred.credential_code,
        "public_token": cred.public_token,
        "verification_path": f"/verify/student/{cred.public_token}",
        "credential_status": eff_status,
        "raw_status": cred.status,
        "identity_verified": bool(student.identity_verified),
        "institution_verified": bool(institution.is_active),
        "show_photo_publicly": cred.show_photo_publicly,
        "show_social_links_publicly": cred.show_social_links_publicly,
        "issued_at": cred.issued_at.isoformat(),
        "expires_at": cred.expires_at.isoformat() if cred.expires_at else None,
        "revoked_at": cred.revoked_at.isoformat() if cred.revoked_at else None,
        "revocation_reason": cred.revocation_reason,
        "student_name": user.get_display_name(),
        "designation": designation,
        "student_id": student.enrollment_number,
        "institution_id": str(institution.id),
        "institution_name": institution.name,
        "institution_code": institution.code,
        "course": course,
        "batch": batch,
        "has_photo": has_photo,
        "photo_url": photo_url,
        "verified_competencies": verified_comps[:8],
        "verified_skills_total": len(verified_comps),
        "unverified_competencies": unverified_comps[:6],
        "unverified_skills_total": len(unverified_comps),
        "readiness": readiness,
        "achievements": achievements,
        "badges": badge_items,
        "social_links": social_links,
    }
