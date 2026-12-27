from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from assessments.engine import assign_challenge_for_skill
from assessments.models import AssessmentAssignment
from audit.models import AuditEvent
from config.agent_client import call_agent_endpoint
from notifications.models import Notification
from notifications.service import dispatch_notification
from placements.models import PlacementDrive
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import CompetencyHistory, CompetencyTaxonomy, SkillCompetency
from .serializers import (
    CompetencyClaimSerializer,
    CompetencyHistorySerializer,
    CompetencyTaxonomySerializer,
    SkillCompetencySerializer,
    SkillGapRequestSerializer,
    SkillGapResponseSerializer,
)


class CompetencyListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped competencies or records a new skill claim for a student."""

    permission_by_method = {
        "GET": "competency.view",
        "POST": "competency.claim",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = SkillCompetencySerializer
    # Recruiters strictly see human-verified or assessed competencies, never unverified claims or gaps
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "verification_state__in": [
            SkillCompetency.VerificationState.VERIFIED,
            SkillCompetency.VerificationState.ASSESSED,
        ],
    }

    @extend_schema(
        operation_id="v1_competencies_list",
        responses=SkillCompetencySerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = SkillCompetency.objects.select_related(
            "student", "student__user", "institution", "verified_by", "taxonomy_item"
        ).prefetch_related("evidence_artifacts")
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_competencies_create",
        request=CompetencyClaimSerializer,
        responses={201: SkillCompetencySerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = CompetencyClaimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        skill_clean = data["skill_name"].strip()
        taxonomy_item = CompetencyTaxonomy.objects.filter(
            institution=membership.institution, skill_name__iexact=skill_clean
        ).first()

        comp, created = SkillCompetency.objects.get_or_create(
            institution=membership.institution,
            student=student,
            skill_name=skill_clean,
            defaults={
                "user": request.user,
                "taxonomy_item": taxonomy_item,
                "category": data["category"],
                "claimed_level": data["claimed_level"],
                "verification_state": SkillCompetency.VerificationState.CLAIMED,
                "confidence_score": 25,
            },
        )
        prev_state = comp.verification_state if not created else ""
        if not created:
            if comp.verification_state in {
                SkillCompetency.VerificationState.VERIFIED,
                SkillCompetency.VerificationState.PENDING_HUMAN_APPROVAL,
                SkillCompetency.VerificationState.ASSESSED,
            }:
                return Response(
                    {
                        "detail": (
                            f"Skill '{comp.skill_name}' is currently '{comp.verification_state}'. "
                            "Request reassessment instead of overwriting a verified or assessed record."
                        )
                    },
                    status=status.HTTP_409_CONFLICT,
                )
            comp.claimed_level = data["claimed_level"]
            comp.category = data["category"]
            comp.save(update_fields=["claimed_level", "category", "updated_at"])

        CompetencyHistory.objects.create(
            institution=membership.institution,
            user=request.user,
            competency=comp,
            actor=request.user,
            actor_type="user",
            previous_state=prev_state,
            new_state=comp.verification_state,
            confidence_score=comp.confidence_score,
            rationale=f"Declared personal skill claim ({comp.claimed_level}).",
        )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="competency.claimed",
            entity_type="SkillCompetency",
            entity_id=str(comp.id),
            summary=f"Claimed skill: {comp.skill_name} ({comp.claimed_level})",
        )

        # Auto-assign randomized skill challenge if matching QuestionBank / assessment exists
        # and no pending/in-progress assignment is already active.
        if not AssessmentAssignment.objects.filter(
            institution=membership.institution,
            student=student,
            target_skill__iexact=comp.skill_name,
            status__in=[
                AssessmentAssignment.Status.PENDING,
                AssessmentAssignment.Status.IN_PROGRESS,
            ],
        ).exists():
            assign_challenge_for_skill(
                institution=membership.institution,
                student=student,
                user=request.user,
                competency=comp,
                target_skill=comp.skill_name,
                trigger_reason=AssessmentAssignment.TriggerReason.SKILL_CLAIM,
                difficulty=comp.claimed_level,
                created_by=request.user,
            )
            comp.refresh_from_db()

        return Response(
            self.serializer_class(comp).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CompetencyAppealInputSerializer(serializers.Serializer):
    appeal_notes = serializers.CharField(min_length=5, max_length=1500)


class CompetencyHumanReviewInputSerializer(serializers.Serializer):
    verification_state = serializers.ChoiceField(
        choices=[
            SkillCompetency.VerificationState.VERIFIED,
            SkillCompetency.VerificationState.REJECTED,
            SkillCompetency.VerificationState.REASSESSMENT_REQUIRED,
            SkillCompetency.VerificationState.EXPIRED,
        ]
    )
    verified_level = serializers.ChoiceField(
        choices=SkillCompetency.Proficiency.choices,
        required=False,
    )
    confidence_score = serializers.IntegerField(min_value=0, max_value=100, required=False)
    rationale = serializers.CharField(required=False, allow_blank=True, default="")


class CompetencyAppealView(TenantScopedViewMixin, APIView):
    """Allows a student to appeal or request reassessment on a competency verification."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("competency.appeal")]
    serializer_class = SkillCompetencySerializer

    @extend_schema(operation_id="v1_competency_appeal")
    def post(self, request, institution_id, competency_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        comp = get_object_or_404(
            SkillCompetency,
            id=competency_id,
            institution_id=membership.institution_id,
            student=student,
        )
        ser = CompetencyAppealInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        comp.appeal_status = SkillCompetency.AppealStatus.REQUESTED
        comp.appeal_notes = ser.validated_data["appeal_notes"]
        comp.save(update_fields=["appeal_status", "appeal_notes", "updated_at"])

        CompetencyHistory.objects.create(
            institution=membership.institution,
            user=request.user,
            competency=comp,
            actor=request.user,
            actor_type="user",
            previous_state=comp.verification_state,
            new_state=comp.verification_state,
            confidence_score=comp.confidence_score,
            rationale=f"Student requested appeal / reassessment: {comp.appeal_notes}",
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="competency.appeal_requested",
            entity_type="SkillCompetency",
            entity_id=str(comp.id),
            summary=f"Appeal requested on {comp.skill_name} by {student.enrollment_number}",
        )
        return Response(self.serializer_class(comp).data)


class CompetencyReviewView(TenantScopedViewMixin, APIView):
    """T&P Officer authoritative approval, rejection, expiration, or reassessment trigger."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("competency.review")]
    serializer_class = SkillCompetencySerializer

    @extend_schema(operation_id="v1_competency_review")
    def post(self, request, institution_id, competency_id):
        membership = self.get_verified_membership()
        ser = CompetencyHumanReviewInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        target_state = data["verification_state"]

        with transaction.atomic():
            comp = get_object_or_404(
                SkillCompetency.objects.select_for_update(of=("self",)).select_related("student", "student__user"),
                id=competency_id,
                institution_id=membership.institution_id,
            )
            allowed = comp.ALLOWED_TRANSITIONS.get(comp.verification_state, frozenset())
            if target_state == comp.verification_state or target_state not in allowed:
                return Response(
                    {
                        "detail": (
                            f"Invalid competency transition: '{comp.verification_state}' -> '{target_state}'."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if target_state == SkillCompetency.VerificationState.VERIFIED:
                comp.verified_by = request.user
                comp.verified_at = timezone.now()
                comp.verified_level = data.get("verified_level") or comp.verified_level or comp.claimed_level
                comp.appeal_status = SkillCompetency.AppealStatus.RESOLVED
                comp.rejection_reason = ""
            elif target_state in {
                SkillCompetency.VerificationState.REJECTED,
                SkillCompetency.VerificationState.REASSESSMENT_REQUIRED,
            }:
                comp.rejection_reason = data["rationale"]
                if target_state == SkillCompetency.VerificationState.REASSESSMENT_REQUIRED:
                    comp.reassessment_count += 1
                comp.appeal_status = SkillCompetency.AppealStatus.RESOLVED

            try:
                comp.transition_to(
                    target_state,
                    actor=request.user,
                    actor_type="user",
                    confidence_score=data.get("confidence_score"),
                    rationale=data["rationale"] or f"Officer updated verification state to {target_state}.",
                )
            except ValidationError as exc:
                transaction.set_rollback(True)
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if target_state == SkillCompetency.VerificationState.REASSESSMENT_REQUIRED:
            assign_challenge_for_skill(
                institution=membership.institution,
                student=comp.student,
                user=comp.user,
                competency=comp,
                target_skill=comp.skill_name,
                trigger_reason=AssessmentAssignment.TriggerReason.REASSESSMENT,
                difficulty=comp.claimed_level,
                created_by=request.user,
            )
            comp.refresh_from_db()

        dispatch_notification(
            institution=membership.institution,
            recipient=comp.student.user,
            category=Notification.Category.VERIFICATION,
            title=f"Skill {target_state}: {comp.skill_name}",
            body=data["rationale"] or f"Your competency {comp.skill_name} is now {target_state}.",
            entity_type="SkillCompetency",
            entity_id=str(comp.id),
            idempotency_key=f"comp-review:{comp.id}:{target_state}:{comp.reassessment_count}",
        )
        if target_state == SkillCompetency.VerificationState.VERIFIED:
            from badges.engine import evaluate_badges_for_student

            evaluate_badges_for_student(
                institution=membership.institution,
                student=comp.student,
                actor=request.user,
            )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"competency.{target_state}",
            entity_type="SkillCompetency",
            entity_id=str(comp.id),
            summary=f"Officer marked {comp.skill_name} as {target_state} for {comp.student.enrollment_number}",
        )
        return Response(self.serializer_class(comp).data)


class CompetencyTaxonomyListCreateView(TenantScopedViewMixin, APIView):
    """Lists or defines institutional competency taxonomy entries."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("competency.view")]
    serializer_class = CompetencyTaxonomySerializer

    @extend_schema(
        operation_id="v1_competencies_taxonomy_list",
        responses=CompetencyTaxonomySerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        items = CompetencyTaxonomy.objects.filter(
            institution_id=membership.institution_id
        )
        return Response(self.serializer_class(items, many=True).data)

    @extend_schema(
        operation_id="v1_competencies_taxonomy_create",
        request=CompetencyTaxonomySerializer,
        responses={201: CompetencyTaxonomySerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        if not (
            role_has_permission(membership.role, "competency.review")
            or role_has_permission(membership.role, "institution.settings.view")
        ):
            raise PermissionDenied("Only T&P officers or university admins can define taxonomy entries.")
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = CompetencyTaxonomy.objects.create(
            institution=membership.institution,
            **serializer.validated_data,
        )
        return Response(self.serializer_class(item).data, status=status.HTTP_201_CREATED)


class CompetencyHistoryListView(TenantScopedViewMixin, APIView):
    """Lists competency provenance history strictly scoped by role & recruiter consent."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("competency.view")]
    serializer_class = CompetencyHistorySerializer
    recruiter_filter = {
        "competency__student__is_recruiter_visible": True,
        "competency__verification_state__in": [
            SkillCompetency.VerificationState.VERIFIED,
            SkillCompetency.VerificationState.ASSESSED,
        ],
    }

    @extend_schema(
        operation_id="v1_competencies_history_list",
        responses=CompetencyHistorySerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = CompetencyHistory.objects.select_related(
            "competency", "competency__student", "actor"
        )
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)


class SkillGapAnalysisView(TenantScopedViewMixin, APIView):
    """Runs LangGraph skill-gap & learning-path analysis for a permitted student."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("competency.skill_gap")]
    serializer_class = SkillGapResponseSerializer

    @extend_schema(
        operation_id="v1_competencies_skill_gap",
        request=SkillGapRequestSerializer,
        responses=SkillGapResponseSerializer,
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = SkillGapRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        requested_student_id = data.get("student_id")
        if membership.role == MembershipRole.STUDENT:
            student = get_object_or_404(
                StudentProfile,
                institution_id=membership.institution_id,
                user=request.user,
            )
            if requested_student_id and requested_student_id != student.id:
                raise PermissionDenied(
                    "Students can only run skill-gap analysis on their own profile."
                )
        else:
            if not requested_student_id:
                return Response(
                    {"detail": "student_id is required when analyzing as institutional staff."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            student = get_object_or_404(
                StudentProfile,
                id=requested_student_id,
                institution_id=membership.institution_id,
            )

        target_role = data["target_role"]
        required_skills = list(data.get("required_skills", []))
        if data.get("drive_id"):
            drive = get_object_or_404(
                PlacementDrive,
                id=data["drive_id"],
                institution_id=membership.institution_id,
            )
            target_role = f"{drive.company_name} — {drive.role_title}"
            required_skills = list(drive.required_skills)

        if not required_skills:
            required_skills = ["Python", "Django", "PostgreSQL", "System Design", "Testing"]

        current_skills = list(
            SkillCompetency.objects.filter(
                institution_id=membership.institution_id,
                student=student,
            ).values("skill_name", "verification_state", "confidence_score", "claimed_level")
        )

        agent_payload = call_agent_endpoint(
            "/api/v1/orchestration/skill-gap",
            {
                "tenant_id": str(membership.institution_id),
                "student_id": str(student.id),
                "target_role": target_role,
                "required_skills": required_skills,
                "student_skills": current_skills,
            },
        )

        if agent_payload is None:
            verified_map = {
                s["skill_name"].lower(): s
                for s in current_skills
                if s["verification_state"]
                in (
                    SkillCompetency.VerificationState.VERIFIED,
                    SkillCompetency.VerificationState.ASSESSED,
                )
            }
            matched = [r for r in required_skills if r.lower() in verified_map]
            missing = [r for r in required_skills if r.lower() not in verified_map]
            readiness = int((len(matched) / max(len(required_skills), 1)) * 100)
            gap_details = [
                {
                    "skill": skill,
                    "what_is_missing": f"Human-verified evidence for {skill}",
                    "why_it_matters": f"Required benchmark for {target_role} eligibility.",
                    "what_to_do": f"Build a documented implementation project and submit a {skill} artifact or assessment.",
                    "demonstrating_evidence": "Repository link + passing practical assessment verification.",
                }
                for skill in missing
            ]
            learning_path = [
                {
                    "skill": skill,
                    "milestone": f"Demonstrate verified {skill} implementation for {target_role}",
                    "suggested_check": "Submit repo evidence and complete practical assessment",
                }
                for skill in missing
            ]
            agent_payload = {
                "target_role": target_role,
                "matched_skills": matched,
                "missing_skills": missing,
                "readiness_score": readiness,
                "learning_path": learning_path,
                "gap_details": gap_details,
                "inference_mode": "deterministic_dev_adapter",
                "requires_human_approval": True,
            }

        return Response(agent_payload)
