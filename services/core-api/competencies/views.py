from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from config.agent_client import call_agent_endpoint
from placements.models import PlacementDrive
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import SkillCompetency
from .serializers import (
    CompetencyClaimSerializer,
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
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "verification_state__in": [
            SkillCompetency.VerificationState.VERIFIED,
            SkillCompetency.VerificationState.ASSESSED,
            SkillCompetency.VerificationState.CLAIMED,
        ],
    }

    @extend_schema(
        operation_id="v1_competencies_list",
        responses=SkillCompetencySerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = SkillCompetency.objects.select_related(
            "student", "student__user", "institution", "verified_by"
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
        if membership.role != MembershipRole.STUDENT:
            return Response(
                {"detail": "Only student members can add personal skill claims."},
                status=status.HTTP_403_FORBIDDEN,
            )

        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = CompetencyClaimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        comp, created = SkillCompetency.objects.get_or_create(
            institution=membership.institution,
            student=student,
            skill_name=data["skill_name"].strip(),
            defaults={
                "user": request.user,
                "category": data["category"],
                "claimed_level": data["claimed_level"],
                "verification_state": SkillCompetency.VerificationState.CLAIMED,
                "confidence_score": 25,
            },
        )
        if not created:
            comp.claimed_level = data["claimed_level"]
            comp.category = data["category"]
            comp.save(update_fields=["claimed_level", "category", "updated_at"])

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="competency.claimed",
            entity_type="SkillCompetency",
            entity_id=str(comp.id),
            summary=f"Claimed skill: {comp.skill_name} ({comp.claimed_level})",
        )
        return Response(
            self.serializer_class(comp).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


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
            ).values("skill_name", "verification_state", "confidence_score")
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
            known_map = {s["skill_name"].lower(): s for s in current_skills}
            matched = [r for r in required_skills if r.lower() in known_map]
            missing = [r for r in required_skills if r.lower() not in known_map]
            readiness = int((len(matched) / max(len(required_skills), 1)) * 100)
            learning_path = [
                {
                    "skill": skill,
                    "milestone": f"Build a verified artifact demonstrating {skill}",
                    "suggested_check": "Submit repo + pass practical assessment",
                }
                for skill in missing
            ]
            agent_payload = {
                "target_role": target_role,
                "matched_skills": matched,
                "missing_skills": missing,
                "readiness_score": readiness,
                "learning_path": learning_path,
                "requires_human_approval": True,
            }

        return Response(agent_payload)
