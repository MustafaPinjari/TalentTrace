from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from competencies.models import SkillCompetency
from config.agent_client import call_agent_endpoint
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permissions import (
    HasPermissionCode,
    IsStudentSelfOrInstitutionStaff,
)
from tenants.scoping import TenantScopedViewMixin

from .models import EvidenceArtifact
from .serializers import (
    EvidenceArtifactSerializer,
    EvidenceCreateSerializer,
    EvidenceVerifySerializer,
)


class EvidenceListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped evidence artifacts or submits new student evidence."""

    permission_by_method = {
        "GET": "evidence.view",
        "POST": "evidence.submit",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = EvidenceArtifactSerializer
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "verification_status": EvidenceArtifact.VerificationStatus.VERIFIED,
    }

    @extend_schema(
        operation_id="v1_evidence_list",
        responses=EvidenceArtifactSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = EvidenceArtifact.objects.select_related(
            "student", "student__user", "institution", "verified_by"
        )
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_evidence_create",
        request=EvidenceCreateSerializer,
        responses={201: EvidenceArtifactSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            return Response(
                {"detail": "Only student members can submit evidence artifacts."},
                status=status.HTTP_403_FORBIDDEN,
            )

        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = EvidenceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        artifact = EvidenceArtifact.objects.create(
            institution=membership.institution,
            user=request.user,
            student=student,
            **serializer.validated_data,
        )

        # Link claimed skills to competency records
        for raw_skill in artifact.claimed_skills:
            skill_name = raw_skill.strip()
            if not skill_name:
                continue
            comp, _ = SkillCompetency.objects.get_or_create(
                institution=membership.institution,
                student=student,
                skill_name=skill_name,
                defaults={
                    "user": request.user,
                    "claimed_level": SkillCompetency.Proficiency.INTERMEDIATE,
                    "verification_state": SkillCompetency.VerificationState.CLAIMED,
                    "confidence_score": 35,
                },
            )
            comp.evidence_artifacts.add(artifact)

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="evidence.submitted",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Submitted {artifact.kind}: {artifact.title}",
            payload={
                "sha256_fingerprint": artifact.sha256_fingerprint,
                "claimed_skills": artifact.claimed_skills,
            },
        )
        return Response(
            self.serializer_class(artifact).data,
            status=status.HTTP_201_CREATED,
        )


class EvidenceDetailView(TenantScopedViewMixin, APIView):
    """Retrieves a single evidence artifact enforcing role, ownership, and recruiter consent."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.view")]
    serializer_class = EvidenceArtifactSerializer

    @extend_schema(
        operation_id="v1_evidence_retrieve",
        responses=EvidenceArtifactSerializer,
    )
    def get(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related(
                "student", "student__user", "institution", "verified_by"
            ),
            id=evidence_id,
        )
        self.check_object_permissions(request, artifact)
        if membership.role == MembershipRole.RECRUITER and (
            not artifact.is_recruiter_visible
            or artifact.verification_status
            != EvidenceArtifact.VerificationStatus.VERIFIED
        ):
            return Response(
                {"detail": "Evidence is not verified and consented for recruiter viewing."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(self.serializer_class(artifact).data)


class EvidenceAnalyzeView(TenantScopedViewMixin, APIView):
    """Invokes LangGraph Evidence Intelligence node (advisory only)."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("evidence.analyze"),
        IsStudentSelfOrInstitutionStaff,
    ]
    serializer_class = EvidenceArtifactSerializer

    @extend_schema(
        operation_id="v1_evidence_analyze",
        request=None,
        responses=EvidenceArtifactSerializer,
    )
    def post(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user"),
            id=evidence_id,
        )
        self.check_object_permissions(request, artifact)

        agent_result = call_agent_endpoint(
            "/api/v1/orchestration/analyze-evidence",
            {
                "tenant_id": str(membership.institution_id),
                "student_id": str(artifact.student_id),
                "title": artifact.title,
                "kind": artifact.kind,
                "source_url": artifact.source_url,
                "summary": artifact.summary,
                "claimed_skills": artifact.claimed_skills,
            },
        )

        if agent_result is None:
            agent_result = {
                "source": "core-api-local-fallback",
                "detected_signals": artifact.claimed_skills,
                "suggested_confidence": 65 if artifact.source_url else 45,
                "summary": (
                    "Agent API unreachable; recorded deterministic local signal check "
                    "based on submitted summary and source URI."
                ),
                "requires_human_approval": True,
            }

        artifact.ai_analysis_notes = agent_result
        if artifact.verification_status == EvidenceArtifact.VerificationStatus.SUBMITTED:
            artifact.verification_status = EvidenceArtifact.VerificationStatus.ANALYZED
        artifact.save(update_fields=["ai_analysis_notes", "verification_status", "updated_at"])

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            actor_type=AuditEvent.ActorType.AGENT,
            action="evidence.analyzed",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Analyzed evidence: {artifact.title}",
            payload={"requires_human_approval": True},
        )
        return Response(self.serializer_class(artifact).data)


class EvidenceVerifyView(TenantScopedViewMixin, APIView):
    """Human officer verification gate for submitted evidence artifacts."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("evidence.review"),
    ]
    serializer_class = EvidenceArtifactSerializer

    @extend_schema(
        operation_id="v1_evidence_verify",
        request=EvidenceVerifySerializer,
        responses=EvidenceArtifactSerializer,
    )
    def post(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user"),
            id=evidence_id,
        )
        self.check_object_permissions(request, artifact)

        serializer = EvidenceVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["verification_status"]
        notes = serializer.validated_data["notes"]

        artifact.verification_status = new_status
        artifact.verified_by = request.user
        artifact.verified_at = timezone.now()
        if notes:
            merged = dict(artifact.ai_analysis_notes or {})
            merged["officer_review_notes"] = notes
            artifact.ai_analysis_notes = merged
        artifact.save()

        if new_status == EvidenceArtifact.VerificationStatus.VERIFIED:
            for comp in artifact.competencies.all():
                comp.verification_state = SkillCompetency.VerificationState.VERIFIED
                comp.verified_level = comp.claimed_level
                comp.confidence_score = max(comp.confidence_score, 85)
                comp.verified_by = request.user
                comp.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"evidence.{new_status}",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Officer marked '{artifact.title}' as {new_status}",
            payload={"notes": notes},
        )
        return Response(self.serializer_class(artifact).data)
