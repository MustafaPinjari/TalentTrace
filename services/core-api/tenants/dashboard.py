"""Role-scoped real-data dashboard aggregation and RBAC matrix builders."""

from __future__ import annotations

from django.db.models import Q

from assessments.models import AssessmentAssignment, AssessmentAttempt, PracticalAssessment, QuestionBankItem
from audit.models import AuditEvent
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from integrations.models import GitHubConnection
from notifications.models import Notification
from ops.models import BackgroundJob
from placements.models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer
from students.models import StudentProfile

from .models import InstitutionMembership, MembershipRole
from .permission_codes import (
    PERMISSION_DEFINITIONS,
    ROLE_PERMISSIONS,
    get_permissions_for_role,
    role_has_permission,
)


def _student_dashboard_data(membership: InstitutionMembership) -> dict:
    student = StudentProfile.objects.filter(
        institution_id=membership.institution_id,
        user_id=membership.user_id,
    ).first()
    if student is None:
        return {
            "metrics": {
                "profile_exists": False,
                "recruiter_visible": False,
                "evidence_total": 0,
                "evidence_verified": 0,
                "skills_total": 0,
                "skills_verified": 0,
                "assessment_attempts": 0,
                "assessment_passed": 0,
                "open_drives": PlacementDrive.objects.filter(
                    institution_id=membership.institution_id,
                    status=PlacementDrive.Status.OPEN,
                ).count(),
                "applications_total": 0,
                "applications_approved": 0,
            },
            "module_statuses": [
                {"key": "notifications", "label": "Notifications", "status": "PLANNED"},
                {"key": "settings", "label": "Account Security Settings", "status": "PLANNED"},
            ],
        }

    ev_qs = EvidenceArtifact.objects.filter(
        institution_id=membership.institution_id, student=student
    )
    comp_qs = SkillCompetency.objects.filter(
        institution_id=membership.institution_id, student=student
    )
    att_qs = AssessmentAttempt.objects.filter(
        institution_id=membership.institution_id, student=student
    )
    app_qs = DriveApplication.objects.filter(
        institution_id=membership.institution_id, student=student
    )

    return {
        "metrics": {
            "profile_exists": True,
            "enrollment_number": student.enrollment_number,
            "department": student.department,
            "cgpa": str(student.cgpa),
            "recruiter_visible": student.is_recruiter_visible,
            "evidence_total": ev_qs.count(),
            "evidence_verified": ev_qs.filter(
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED
            ).count(),
            "evidence_pending": ev_qs.filter(
                verification_status__in=[
                    EvidenceArtifact.VerificationStatus.SUBMITTED,
                    EvidenceArtifact.VerificationStatus.ANALYZED,
                ]
            ).count(),
            "skills_total": comp_qs.count(),
            "skills_verified": comp_qs.filter(
                verification_state=SkillCompetency.VerificationState.VERIFIED
            ).count(),
            "assessment_attempts": att_qs.count(),
            "assessment_passed": att_qs.filter(
                status=AssessmentAttempt.Status.PASSED
            ).count(),
            "pending_assignments": AssessmentAssignment.objects.filter(
                institution_id=membership.institution_id,
                student=student,
                status__in=[
                    AssessmentAssignment.Status.PENDING,
                    AssessmentAssignment.Status.IN_PROGRESS,
                ],
            ).count(),
            "interviews_scheduled": InterviewRound.objects.filter(
                institution_id=membership.institution_id,
                student=student,
            ).count(),
            "offers_released": PlacementOffer.objects.filter(
                institution_id=membership.institution_id,
                student=student,
                status__in=[PlacementOffer.Status.RELEASED, PlacementOffer.Status.ACCEPTED],
            ).count(),
            "unread_notifications": Notification.objects.filter(
                institution_id=membership.institution_id,
                recipient_id=membership.user_id,
                is_read=False,
            ).count(),
            "github_connected": GitHubConnection.objects.filter(
                institution_id=membership.institution_id,
                student=student,
                is_active=True,
            ).exists(),
            "open_drives": PlacementDrive.objects.filter(
                institution_id=membership.institution_id,
                status=PlacementDrive.Status.OPEN,
            ).count(),
            "applications_total": app_qs.count(),
            "applications_approved": app_qs.filter(
                human_decision=DriveApplication.HumanDecision.APPROVED
            ).count(),
        },
        "module_statuses": [
            {"key": "randomized_assessments", "label": "Randomized Assessments & Code Defense", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "notifications", "label": "In-App Notifications Feed", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "github_oauth", "label": "GitHub OAuth Repo Verification", "status": "IMPLEMENTED_NOT_FULLY_VERIFIED"},
            {"key": "settings", "label": "MFA & Account Security Settings", "status": "PLANNED"},
        ],
    }


def _tpo_dashboard_data(membership: InstitutionMembership) -> dict:
    inst_id = membership.institution_id
    chain_valid, event_count = AuditEvent.verify_chain(inst_id)
    return {
        "metrics": {
            "students_total": StudentProfile.objects.filter(institution_id=inst_id).count(),
            "students_consented": StudentProfile.objects.filter(
                institution_id=inst_id, is_recruiter_visible=True
            ).count(),
            "evidence_pending_review": EvidenceArtifact.objects.filter(
                institution_id=inst_id,
                verification_status__in=[
                    EvidenceArtifact.VerificationStatus.SUBMITTED,
                    EvidenceArtifact.VerificationStatus.ANALYZED,
                ],
            ).count(),
            "evidence_verified": EvidenceArtifact.objects.filter(
                institution_id=inst_id,
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            ).count(),
            "skills_verified": SkillCompetency.objects.filter(
                institution_id=inst_id,
                verification_state=SkillCompetency.VerificationState.VERIFIED,
            ).count(),
            "assessments_active": PracticalAssessment.objects.filter(
                institution_id=inst_id, is_active=True
            ).count(),
            "attempts_pending_review": AssessmentAttempt.objects.filter(
                institution_id=inst_id,
                status=AssessmentAttempt.Status.SUBMITTED,
            ).count(),
            "flagged_integrity_attempts": AssessmentAttempt.objects.filter(
                institution_id=inst_id,
                integrity_status="advisory_flag",
            ).count(),
            "question_bank_items": QuestionBankItem.objects.filter(
                institution_id=inst_id, is_active=True
            ).count(),
            "interviews_total": InterviewRound.objects.filter(institution_id=inst_id).count(),
            "offers_total": PlacementOffer.objects.filter(institution_id=inst_id).count(),
            "open_drives": PlacementDrive.objects.filter(
                institution_id=inst_id, status=PlacementDrive.Status.OPEN
            ).count(),
            "applications_pending_decision": DriveApplication.objects.filter(
                institution_id=inst_id,
                human_decision=DriveApplication.HumanDecision.PENDING,
            ).count(),
            "applications_approved": DriveApplication.objects.filter(
                institution_id=inst_id,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            ).count(),
            "audit_event_count": event_count,
            "audit_chain_valid": chain_valid,
        },
        "module_statuses": [
            {"key": "interviews", "label": "Interview Scheduling & Panels", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "offers", "label": "Offer Approval & Release Workflow", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "reports", "label": "Institutional Placement Reports Export", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "notifications", "label": "Officer Notifications", "status": "IMPLEMENTED_AND_TESTED"},
        ],
    }


def _recruiter_dashboard_data(membership: InstitutionMembership) -> dict:
    inst_id = membership.institution_id
    visible_drives = PlacementDrive.objects.filter(
        institution_id=inst_id,
    ).filter(Q(is_recruiter_visible=True) | Q(created_by_id=membership.user_id))

    return {
        "metrics": {
            "consented_candidates": StudentProfile.objects.filter(
                institution_id=inst_id, is_recruiter_visible=True
            ).count(),
            "verified_consented_evidence": EvidenceArtifact.objects.filter(
                institution_id=inst_id,
                student__is_recruiter_visible=True,
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            ).count(),
            "consented_verified_skills": SkillCompetency.objects.filter(
                institution_id=inst_id,
                student__is_recruiter_visible=True,
                verification_state=SkillCompetency.VerificationState.VERIFIED,
            ).count(),
            "visible_drives": visible_drives.count(),
            "own_created_drives": PlacementDrive.objects.filter(
                institution_id=inst_id, created_by_id=membership.user_id
            ).count(),
            "approved_consented_applicants": DriveApplication.objects.filter(
                institution_id=inst_id,
                student__is_recruiter_visible=True,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            )
            .filter(
                Q(drive__is_recruiter_visible=True)
                | Q(drive__created_by_id=membership.user_id)
            )
            .count(),
            "interviews_scheduled": InterviewRound.objects.filter(
                institution_id=inst_id,
                student__is_recruiter_visible=True,
                application__human_decision=DriveApplication.HumanDecision.APPROVED,
            )
            .filter(
                Q(drive__is_recruiter_visible=True)
                | Q(drive__created_by_id=membership.user_id)
            )
            .count(),
            "offers_issued": PlacementOffer.objects.filter(
                institution_id=inst_id,
                offered_by_id=membership.user_id,
            ).count(),
        },
        "module_statuses": [
            {"key": "interview_pipeline", "label": "Interview Pipeline & Feedback", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "offer_management", "label": "Offer Management", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "company_profile", "label": "Recruiter Company Profile", "status": "PLANNED"},
            {"key": "hiring_analytics", "label": "Recruiter Hiring Analytics", "status": "IMPLEMENTED_NOT_FULLY_VERIFIED"},
        ],
    }


def _admin_dashboard_data(membership: InstitutionMembership) -> dict:
    inst_id = membership.institution_id
    memberships_qs = InstitutionMembership.objects.filter(institution_id=inst_id)
    active_memberships = memberships_qs.filter(is_active=True, status="active")
    chain_valid, event_count = AuditEvent.verify_chain(inst_id)

    return {
        "metrics": {
            "memberships_total": memberships_qs.count(),
            "memberships_active": active_memberships.count(),
            "students_count": active_memberships.filter(role=MembershipRole.STUDENT).count(),
            "tp_officers_count": active_memberships.filter(role=MembershipRole.TP_OFFICER).count(),
            "recruiters_count": active_memberships.filter(role=MembershipRole.RECRUITER).count(),
            "admins_count": active_memberships.filter(role=MembershipRole.UNIVERSITY_ADMIN).count(),
            "drives_total": PlacementDrive.objects.filter(institution_id=inst_id).count(),
            "applications_total": DriveApplication.objects.filter(institution_id=inst_id).count(),
            "applications_approved": DriveApplication.objects.filter(
                institution_id=inst_id,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            ).count(),
            "evidence_verified": EvidenceArtifact.objects.filter(
                institution_id=inst_id,
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            ).count(),
            "question_bank_items": QuestionBankItem.objects.filter(
                institution_id=inst_id, is_active=True
            ).count(),
            "jobs_dead_letter": BackgroundJob.objects.filter(
                institution_id=inst_id, status=BackgroundJob.Status.DEAD_LETTER
            ).count(),
            "audit_event_count": event_count,
            "audit_chain_valid": chain_valid,
        },
        "module_statuses": [
            {"key": "departments", "label": "Branches & Departments Management", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "question_bank", "label": "Question Bank & Taxonomy Governance", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "ops_monitoring", "label": "Queue & Service Operations Monitor", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "compliance_exports", "label": "Institutional CSV & XLSX Exports", "status": "IMPLEMENTED_AND_TESTED"},
            {"key": "subscription", "label": "Institutional Subscription & Billing", "status": "PLANNED"},
        ],
    }


def build_role_dashboard_payload(membership: InstitutionMembership) -> dict:
    """Returns role-scoped real database dashboard metrics and status indicators."""
    builders = {
        MembershipRole.STUDENT: _student_dashboard_data,
        MembershipRole.TP_OFFICER: _tpo_dashboard_data,
        MembershipRole.RECRUITER: _recruiter_dashboard_data,
        MembershipRole.UNIVERSITY_ADMIN: _admin_dashboard_data,
    }
    builder = builders[membership.role]
    data = builder(membership)
    return {
        "institution": {
            "id": str(membership.institution.id),
            "name": membership.institution.name,
            "slug": membership.institution.slug,
            "code": membership.institution.code,
            "domain": membership.institution.domain,
            "is_active": membership.institution.is_active,
        },
        "membership": {
            "id": str(membership.id),
            "role": membership.role,
            "status": membership.status,
            "is_active": membership.is_active,
            "is_recruiter_visible": membership.is_recruiter_visible,
            "permissions": list(get_permissions_for_role(membership.role)),
        },
        "metrics": data["metrics"],
        "module_statuses": data["module_statuses"],
    }


def build_rbac_matrix_payload(membership: InstitutionMembership) -> dict:
    """Returns effective permissions for the user and full matrix for University Admins."""
    payload = {
        "institution_id": str(membership.institution_id),
        "active_role": membership.role,
        "granted_permissions": list(get_permissions_for_role(membership.role)),
        "full_matrix_available": role_has_permission(
            membership.role, "institution.settings.view"
        ),
        "roles": {},
        "catalog": [],
    }
    if payload["full_matrix_available"]:
        payload["roles"] = {
            role: sorted(codes) for role, codes in ROLE_PERMISSIONS.items()
        }
        payload["catalog"] = [
            {
                "code": item.code,
                "resource": item.resource,
                "action": item.action,
                "description": item.description,
            }
            for item in PERMISSION_DEFINITIONS
        ]
    return payload
