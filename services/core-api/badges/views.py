"""Tenant-scoped API views for Achievement Badges, Progress, Evaluation, Admin Criteria & Verification."""

from __future__ import annotations

import uuid

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.permissions import HasPermissionCode
from tenants.rls import db_tenant_context
from tenants.scoping import TenantScopedViewMixin

from .engine import (
    _load_student_facts,
    ensure_badge_catalog,
    evaluate_badge_progress,
    evaluate_badges_for_student,
)
from .models import BadgeDefinition, StudentBadgeAward
from .serializers import (
    BadgeDefinitionSerializer,
    BadgeEvaluateRequestSerializer,
    BadgeRevokeSerializer,
    StudentBadgeAwardSerializer,
)


class BadgeDefinitionListView(TenantScopedViewMixin, APIView):
    """Lists all institutional badge definitions and criteria."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("badge.view")]
    serializer_class = BadgeDefinitionSerializer

    @extend_schema(operation_id="v1_badges_definitions_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        ensure_badge_catalog(membership.institution)
        qs = BadgeDefinition.objects.filter(institution_id=membership.institution_id)
        if request.query_params.get("core_only") in {"1", "true", "yes"}:
            qs = qs.filter(is_core_22=True)
        return Response(BadgeDefinitionSerializer(qs, many=True).data)


class BadgeDefinitionDetailView(TenantScopedViewMixin, APIView):
    """Allows University Admins to configure badge criteria, rarity, or active status."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("badge.manage")]
    serializer_class = BadgeDefinitionSerializer

    @extend_schema(operation_id="v1_badges_definition_patch")
    def patch(self, request, institution_id, definition_id):
        membership = self.get_verified_membership()
        defn = get_object_or_404(
            BadgeDefinition, id=definition_id, institution_id=membership.institution_id
        )
        serializer = BadgeDefinitionSerializer(defn, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="badge.definition_updated",
            entity_type="BadgeDefinition",
            entity_id=str(defn.id),
            summary=f"Admin updated badge definition '{defn.name}'",
            payload={"threshold": defn.threshold, "is_active": defn.is_active},
        )
        return Response(serializer.data)


class StudentBadgeCollectionView(TenantScopedViewMixin, APIView):
    """Role-scoped Achievement Badge gallery returning earned, locked, progress, and recent awards."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("badge.view")]
    serializer_class = StudentBadgeAwardSerializer

    @extend_schema(operation_id="v1_badges_collection")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        ensure_badge_catalog(membership.institution)
        requested_student_id = request.query_params.get("student_id")
        scope = request.query_params.get("scope", "core")  # "core" (22) or "all" (113)

        target_student: StudentProfile | None = None
        if membership.role == MembershipRole.STUDENT:
            target_student = get_object_or_404(
                StudentProfile, institution_id=membership.institution_id, user=request.user
            )
            if requested_student_id and str(target_student.id) != str(requested_student_id):
                raise PermissionDenied("Students may only inspect their own achievement badges.")
        elif membership.role == MembershipRole.RECRUITER:
            if requested_student_id:
                target_student = get_object_or_404(
                    StudentProfile,
                    id=requested_student_id,
                    institution_id=membership.institution_id,
                    is_recruiter_visible=True,
                    status=StudentProfile.Status.ACTIVE,
                )
            else:
                earned_qs = (
                    StudentBadgeAward.objects.filter(
                        institution_id=membership.institution_id,
                        status=StudentBadgeAward.Status.EARNED,
                        student__is_recruiter_visible=True,
                        student__status=StudentProfile.Status.ACTIVE,
                    )
                    .select_related("badge", "student", "student__user")
                    .order_by("-earned_at")
                )
                return Response(
                    {
                        "student": None,
                        "earned": StudentBadgeAwardSerializer(earned_qs, many=True).data,
                        "locked": [],
                        "recent_earned": StudentBadgeAwardSerializer(earned_qs[:8], many=True).data,
                        "revoked": [],
                        "summary": {"earned_count": earned_qs.count(), "total_available": 22},
                    }
                )
        else:
            # T&P Officer or University Admin
            if requested_student_id:
                target_student = get_object_or_404(
                    StudentProfile, id=requested_student_id, institution_id=membership.institution_id
                )
            else:
                cohort_earned = (
                    StudentBadgeAward.objects.filter(
                        institution_id=membership.institution_id,
                        status=StudentBadgeAward.Status.EARNED,
                    )
                    .select_related("badge", "student", "student__user")
                    .order_by("-earned_at")
                )
                revoked_qs = (
                    StudentBadgeAward.objects.filter(
                        institution_id=membership.institution_id,
                        status=StudentBadgeAward.Status.REVOKED,
                    )
                    .select_related("badge", "student", "student__user")
                    .order_by("-revoked_at")
                )
                return Response(
                    {
                        "student": None,
                        "earned": StudentBadgeAwardSerializer(cohort_earned, many=True).data,
                        "locked": [],
                        "recent_earned": StudentBadgeAwardSerializer(cohort_earned[:12], many=True).data,
                        "revoked": StudentBadgeAwardSerializer(revoked_qs, many=True).data,
                        "summary": {
                            "earned_count": cohort_earned.count(),
                            "revoked_count": revoked_qs.count(),
                            "total_available": BadgeDefinition.objects.filter(
                                institution_id=membership.institution_id, is_active=True
                            ).count(),
                        },
                    }
                )

        # Single-student view (Student self, TPO/Admin targeting student, or Recruiter targeting consented student)
        defs_qs = BadgeDefinition.objects.filter(
            institution_id=membership.institution_id, is_active=True
        )
        if scope == "core":
            defs_qs = defs_qs.filter(is_core_22=True)
        definitions = list(defs_qs)

        awards_qs = StudentBadgeAward.objects.filter(
            institution_id=membership.institution_id,
            student=target_student,
        ).select_related("badge", "student", "student__user")
        awards_by_badge_id = {aw.badge_id: aw for aw in awards_qs}

        earned_list = [
            StudentBadgeAwardSerializer(aw).data
            for aw in awards_qs
            if aw.status == StudentBadgeAward.Status.EARNED
            and (scope != "core" or aw.badge.is_core_22)
        ]

        # Recruiters only inspect earned verified badges, never locked/revoked progress
        if membership.role == MembershipRole.RECRUITER:
            return Response(
                {
                    "student": {
                        "id": str(target_student.id),
                        "full_name": target_student.user.full_name,
                        "enrollment_number": target_student.enrollment_number,
                    },
                    "earned": earned_list,
                    "locked": [],
                    "recent_earned": earned_list[:6],
                    "revoked": [],
                    "summary": {
                        "earned_count": len(earned_list),
                        "total_available": len(definitions),
                    },
                }
            )

        facts = _load_student_facts(membership.institution, target_student)
        locked_list = []
        revoked_list = []
        eligible_count = 0
        for defn in definitions:
            aw = awards_by_badge_id.get(defn.id)
            if aw and aw.status == StudentBadgeAward.Status.EARNED:
                continue
            if aw and aw.status == StudentBadgeAward.Status.REVOKED:
                revoked_list.append(StudentBadgeAwardSerializer(aw).data)
                continue
            eligible, pct, detail, _ = evaluate_badge_progress(target_student, defn, facts)
            if eligible:
                eligible_count += 1
            locked_list.append(
                {
                    "definition": BadgeDefinitionSerializer(defn).data,
                    "eligible": bool(eligible),
                    "progress_percent": pct,
                    "progress_detail": detail,
                }
            )

        return Response(
            {
                "student": {
                    "id": str(target_student.id),
                    "full_name": target_student.user.full_name,
                    "enrollment_number": target_student.enrollment_number,
                },
                "earned": earned_list,
                "locked": locked_list,
                "recent_earned": earned_list[:6],
                "revoked": revoked_list,
                "summary": {
                    "earned_count": len(earned_list),
                    "eligible_count": eligible_count,
                    "locked_count": len(locked_list),
                    "total_available": len(definitions),
                    "technical_earned": sum(1 for x in earned_list if x["badge_group"] == "technical"),
                    "achievement_earned": sum(1 for x in earned_list if x["badge_group"] == "achievement"),
                    "milestone_earned": sum(1 for x in earned_list if x["badge_group"] == "milestone"),
                },
            }
        )


class BadgeEvaluateView(TenantScopedViewMixin, APIView):
    """Permits TPO Officers (never students) to trigger verified badge re-evaluation."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("badge.review")]
    serializer_class = BadgeEvaluateRequestSerializer

    @extend_schema(operation_id="v1_badges_evaluate")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        ser = BadgeEvaluateRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        student_id = ser.validated_data.get("student_id")
        if student_id:
            students = [
                get_object_or_404(
                    StudentProfile, id=student_id, institution_id=membership.institution_id
                )
            ]
        else:
            students = list(
                StudentProfile.objects.filter(institution_id=membership.institution_id).select_related("user")
            )

        total_new = 0
        for st in students:
            total_new += len(
                evaluate_badges_for_student(
                    institution=membership.institution,
                    student=st,
                    actor=request.user,
                )
            )
        return Response({"evaluated_students": len(students), "newly_awarded": total_new})


class BadgeAwardRevokeView(TenantScopedViewMixin, APIView):
    """Allows University Admins to revoke an improperly earned badge with an audit reason."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("badge.manage")]
    serializer_class = BadgeRevokeSerializer

    @extend_schema(operation_id="v1_badges_award_revoke")
    def post(self, request, institution_id, award_id):
        membership = self.get_verified_membership()
        if not role_has_permission(membership.role, "badge.manage"):
            raise PermissionDenied("Only authorized University Administrators may revoke badges.")
        award = get_object_or_404(
            StudentBadgeAward.objects.select_related("badge", "student"),
            id=award_id,
            institution_id=membership.institution_id,
        )
        ser = BadgeRevokeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        award.status = StudentBadgeAward.Status.REVOKED
        award.revoked_by = request.user
        award.revoked_at = timezone.now()
        award.revocation_reason = ser.validated_data["reason"]
        award.save(update_fields=["status", "revoked_by", "revoked_at", "revocation_reason"])
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="badge.revoked",
            entity_type="StudentBadgeAward",
            entity_id=str(award.id),
            summary=f"Admin revoked badge '{award.badge.name}' for {award.student.enrollment_number}",
            payload={"reason": award.revocation_reason},
        )
        return Response(StudentBadgeAwardSerializer(award).data)


class BadgeVerificationPublicView(APIView):
    """Tenant-bound cryptographic badge verification check via unique verification_code."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_badges_verify_code")
    def get(self, request, institution_id, verification_code):
        try:
            inst_uuid = uuid.UUID(str(institution_id))
            code_uuid = uuid.UUID(str(verification_code))
        except ValueError:
            return Response({"detail": "Invalid verification identifier."}, status=status.HTTP_400_BAD_REQUEST)

        with db_tenant_context(inst_uuid):
            award = (
                StudentBadgeAward.objects.select_related(
                    "badge", "student", "student__user", "institution"
                )
                .filter(institution_id=inst_uuid, verification_code=code_uuid)
                .first()
            )
            if award is None or award.status != StudentBadgeAward.Status.EARNED:
                return Response(
                    {"verified": False, "detail": "Badge verification record not found or revoked."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            holder = (
                award.student.user.full_name
                if award.student.is_recruiter_visible
                else "Verified Institutional Student"
            )
            return Response(
                {
                    "verified": True,
                    "verification_code": str(award.verification_code),
                    "badge_name": award.badge.name,
                    "category": award.badge.category,
                    "rarity": award.badge.rarity,
                    "image_path": award.badge.image_path,
                    "institution_name": award.institution.name,
                    "holder": holder,
                    "earned_at": award.earned_at.isoformat(),
                    "verification_requirement": award.badge.verification_requirement,
                }
            )


class GlobalBadgeVerificationPublicView(APIView):
    """Unauthenticated global credential verification by cryptographic verification_code UUID."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_badges_verify_global")
    def get(self, request, verification_code):
        from tenants.models import Institution

        try:
            code_uuid = uuid.UUID(str(verification_code))
        except ValueError:
            return Response({"detail": "Invalid verification code."}, status=status.HTTP_400_BAD_REQUEST)

        # Resolve tenant strictly via active institutions under DB RLS context, exposing zero PII.
        for inst_id in Institution.objects.filter(is_active=True).values_list("id", flat=True):
            with db_tenant_context(inst_id):
                award = (
                    StudentBadgeAward.objects.select_related(
                        "badge", "student", "student__user", "institution"
                    )
                    .filter(institution_id=inst_id, verification_code=code_uuid)
                    .first()
                )
                if award is not None:
                    if award.status != StudentBadgeAward.Status.EARNED:
                        return Response(
                            {
                                "verified": False,
                                "revoked": True,
                                "detail": "Badge credential has been revoked by issuing institution.",
                            },
                            status=status.HTTP_404_NOT_FOUND,
                        )
                    holder = (
                        award.student.user.get_display_name()
                        if award.student.is_recruiter_visible
                        else "Verified Institutional Student"
                    )
                    return Response(
                        {
                            "verified": True,
                            "verification_code": str(award.verification_code),
                            "badge_name": award.badge.name,
                            "description": award.badge.description,
                            "category": award.badge.category,
                            "rarity": award.badge.rarity,
                            "image_path": award.badge.image_path,
                            "institution_id": str(award.institution_id),
                            "institution_name": award.institution.name,
                            "holder": holder,
                            "earned_at": award.earned_at.isoformat(),
                            "verification_requirement": award.badge.verification_requirement,
                        }
                    )

        return Response(
            {"verified": False, "detail": "Verification code not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
