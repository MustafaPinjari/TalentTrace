"""Centralized RBAC permission-code definitions and role policy mappings.

All authorization in TalentTrace is resolved server-side from verified active
InstitutionMembership records. Client-supplied roles or institution IDs are
never trusted as authorization sources.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import MembershipRole


@dataclass(frozen=True)
class PermissionDefinition:
    code: str
    resource: str
    action: str
    description: str


PERMISSION_DEFINITIONS: tuple[PermissionDefinition, ...] = (
    PermissionDefinition(
        "dashboard.view",
        "dashboard",
        "view",
        "View role-scoped institutional dashboard summary.",
    ),
    PermissionDefinition(
        "student.profile.view",
        "student_profile",
        "view",
        "View student dossiers permitted by role ownership or consent.",
    ),
    PermissionDefinition(
        "student.profile.view_all",
        "student_profile",
        "view_all",
        "View full student directory across the verified institution.",
    ),
    PermissionDefinition(
        "student.profile.update",
        "student_profile",
        "update",
        "Update own student portfolio links, bio, and recruiter visibility consent.",
    ),
    PermissionDefinition(
        "student.profile.manage",
        "student_profile",
        "manage",
        "Onboard students, update academic standing, verify education records, and manage departments/imports.",
    ),
    PermissionDefinition(
        "evidence.submit",
        "evidence",
        "submit",
        "Submit personal evidence artifacts within the verified institution.",
    ),
    PermissionDefinition(
        "evidence.view",
        "evidence",
        "view",
        "View evidence artifacts permitted by ownership, staff role, or verified consent.",
    ),
    PermissionDefinition(
        "evidence.analyze",
        "evidence",
        "analyze",
        "Run advisory evidence analysis on permitted student artifacts.",
    ),
    PermissionDefinition(
        "evidence.review",
        "evidence",
        "review",
        "Verify or flag submitted student evidence artifacts (T&P Officer).",
    ),
    PermissionDefinition(
        "competency.view",
        "competency",
        "view",
        "View skill competency records permitted by role or consent.",
    ),
    PermissionDefinition(
        "competency.claim",
        "competency",
        "claim",
        "Declare personal skill claims linked to student profile.",
    ),
    PermissionDefinition(
        "competency.review",
        "competency",
        "review",
        "Verify or update competency assessment state via evidence/assessment review.",
    ),
    PermissionDefinition(
        "competency.skill_gap",
        "competency",
        "skill_gap",
        "Run advisory skill-gap and learning-path analysis.",
    ),
    PermissionDefinition(
        "assessment.view",
        "assessment",
        "view",
        "View active practical assessments and permitted attempts.",
    ),
    PermissionDefinition(
        "assessment.manage",
        "assessment",
        "manage",
        "Create and publish practical assessments for the institution.",
    ),
    PermissionDefinition(
        "assessment.attempt.submit",
        "assessment_attempt",
        "submit",
        "Submit student solutions for practical assessments.",
    ),
    PermissionDefinition(
        "assessment.attempt.review",
        "assessment_attempt",
        "review",
        "Evaluate and score student assessment attempts.",
    ),
    PermissionDefinition(
        "placement.drive.view",
        "placement_drive",
        "view",
        "View authorized placement drives within the verified institution.",
    ),
    PermissionDefinition(
        "placement.drive.manage",
        "placement_drive",
        "manage",
        "Create and manage institutional campus placement drives.",
    ),
    PermissionDefinition(
        "placement.application.apply",
        "drive_application",
        "apply",
        "Apply to open campus placement drives as a student.",
    ),
    PermissionDefinition(
        "placement.application.view",
        "drive_application",
        "view",
        "View applications permitted by ownership, staff role, or approved consent.",
    ),
    PermissionDefinition(
        "placement.application.shortlist",
        "drive_application",
        "shortlist",
        "Trigger advisory AI shortlisting without bypassing human approval.",
    ),
    PermissionDefinition(
        "placement.application.review",
        "drive_application",
        "review",
        "Execute human-in-the-loop placement eligibility approval or rejection.",
    ),
    PermissionDefinition(
        "recruiter.job.manage",
        "placement_drive",
        "manage_own",
        "Create and manage recruiter-owned job drives within an institution.",
    ),
    PermissionDefinition(
        "recruiter.candidate.view",
        "candidate",
        "view_consented",
        "View consented recruiter-visible talent profiles and verified dossiers.",
    ),
    PermissionDefinition(
        "institution.membership.view",
        "membership",
        "view",
        "View institutional memberships (self-scoped for students, full for staff/admin).",
    ),
    PermissionDefinition(
        "institution.membership.manage",
        "membership",
        "manage",
        "Assign, update, activate, or revoke institutional memberships and roles.",
    ),
    PermissionDefinition(
        "institution.settings.view",
        "institution",
        "view_governance",
        "Inspect institutional profile, RBAC policy matrix, and governance summary.",
    ),
    PermissionDefinition(
        "audit.view",
        "audit_event",
        "view",
        "Inspect the institution's hash-chained audit ledger and chain validity.",
    ),
    PermissionDefinition(
        "competency.appeal",
        "competency",
        "appeal",
        "Request reassessment or appeal a flagged/failed skill verification.",
    ),
    PermissionDefinition(
        "assessment.bank.view",
        "question_bank",
        "view",
        "Browse question bank entries and evaluation rubrics (staff/admin).",
    ),
    PermissionDefinition(
        "assessment.bank.manage",
        "question_bank",
        "manage",
        "Create, version, activate, or retire question bank items.",
    ),
    PermissionDefinition(
        "assessment.review.integrity",
        "assessment_attempt",
        "review_integrity",
        "Inspect AST plagiarism, behavioral telemetry, and code-defense signals.",
    ),
    PermissionDefinition(
        "github.connect",
        "github_integration",
        "connect",
        "Connect, sync, link, or revoke personal GitHub repository evidence.",
    ),
    PermissionDefinition(
        "placement.interview.view",
        "interview_round",
        "view",
        "View permitted interview schedules, rounds, and evaluations.",
    ),
    PermissionDefinition(
        "placement.interview.manage",
        "interview_round",
        "manage",
        "Schedule, reschedule, cancel, and record feedback for interview rounds.",
    ),
    PermissionDefinition(
        "placement.offer.view",
        "placement_offer",
        "view",
        "View authorized placement offers (confidentiality enforced per role).",
    ),
    PermissionDefinition(
        "placement.offer.manage",
        "placement_offer",
        "manage",
        "Create, approve, release, or withdraw placement offers.",
    ),
    PermissionDefinition(
        "notification.view",
        "notification",
        "view",
        "Read personal in-app notifications and preference settings.",
    ),
    PermissionDefinition(
        "notification.manage",
        "notification",
        "manage",
        "Update notification preferences and mark notifications read.",
    ),
    PermissionDefinition(
        "report.view",
        "report",
        "view",
        "View institutional placement, readiness, and competency analytics reports.",
    ),
    PermissionDefinition(
        "report.export",
        "report",
        "export",
        "Export authorized institutional reports in CSV or XLSX format.",
    ),
    PermissionDefinition(
        "ops.monitor.view",
        "ops_queue",
        "view",
        "Inspect background job queues, runner health, and execution failures.",
    ),
    PermissionDefinition(
        "badge.view",
        "badge",
        "view",
        "View achievement badges, criteria, and earned status permitted by role and consent.",
    ),
    PermissionDefinition(
        "badge.review",
        "badge",
        "review",
        "Review student achievement evidence and re-evaluate verified badge eligibility.",
    ),
    PermissionDefinition(
        "badge.manage",
        "badge",
        "manage",
        "Manage institutional badge definitions, criteria thresholds, and revocations.",
    ),
)

ALL_PERMISSION_CODES: frozenset[str] = frozenset(
    item.code for item in PERMISSION_DEFINITIONS
)


ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    MembershipRole.STUDENT: frozenset(
        {
            "dashboard.view",
            "student.profile.view",
            "student.profile.update",
            "evidence.submit",
            "evidence.view",
            "evidence.analyze",
            "competency.view",
            "competency.claim",
            "competency.appeal",
            "competency.skill_gap",
            "assessment.view",
            "assessment.attempt.submit",
            "github.connect",
            "placement.drive.view",
            "placement.application.apply",
            "placement.application.view",
            "placement.interview.view",
            "placement.offer.view",
            "notification.view",
            "notification.manage",
            "badge.view",
            "institution.membership.view",
        }
    ),
    MembershipRole.TP_OFFICER: frozenset(
        {
            "dashboard.view",
            "student.profile.view",
            "student.profile.view_all",
            "student.profile.manage",
            "evidence.view",
            "evidence.analyze",
            "evidence.review",
            "competency.view",
            "competency.review",
            "competency.skill_gap",
            "assessment.view",
            "assessment.manage",
            "assessment.bank.view",
            "assessment.bank.manage",
            "assessment.attempt.review",
            "assessment.review.integrity",
            "placement.drive.view",
            "placement.drive.manage",
            "placement.application.view",
            "placement.application.shortlist",
            "placement.application.review",
            "placement.interview.view",
            "placement.interview.manage",
            "placement.offer.view",
            "placement.offer.manage",
            "notification.view",
            "notification.manage",
            "report.view",
            "report.export",
            "ops.monitor.view",
            "badge.view",
            "badge.review",
            "institution.membership.view",
            "audit.view",
        }
    ),
    MembershipRole.RECRUITER: frozenset(
        {
            "dashboard.view",
            "student.profile.view",
            "evidence.view",
            "competency.view",
            "assessment.view",
            "placement.drive.view",
            "placement.application.view",
            "placement.interview.view",
            "placement.interview.manage",
            "placement.offer.view",
            "placement.offer.manage",
            "notification.view",
            "notification.manage",
            "badge.view",
            "recruiter.job.manage",
            "recruiter.candidate.view",
        }
    ),
    MembershipRole.UNIVERSITY_ADMIN: frozenset(
        {
            "dashboard.view",
            "student.profile.view",
            "student.profile.view_all",
            "evidence.view",
            "competency.view",
            "assessment.view",
            "assessment.bank.view",
            "assessment.bank.manage",
            "placement.drive.view",
            "placement.application.view",
            "placement.interview.view",
            "placement.offer.view",
            "notification.view",
            "notification.manage",
            "report.view",
            "report.export",
            "ops.monitor.view",
            "badge.view",
            "badge.manage",
            "institution.membership.view",
            "institution.membership.manage",
            "institution.settings.view",
            "audit.view",
        }
    ),
}


def get_permissions_for_role(role: str) -> tuple[str, ...]:
    """Returns sorted permission codes granted to a verified MembershipRole."""
    return tuple(sorted(ROLE_PERMISSIONS.get(role, frozenset())))


def role_has_permission(role: str, permission_code: str) -> bool:
    """Checks whether an authoritative MembershipRole grants the given code."""
    return permission_code in ROLE_PERMISSIONS.get(role, frozenset())
