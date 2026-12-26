from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from competencies.models import CompetencyHistory, CompetencyTaxonomy, SkillCompetency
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
    parser_classes = [JSONParser, MultiPartParser, FormParser]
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
        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = EvidenceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        attachment = validated.get("attachment")
        extra_meta = {}
        if attachment is not None:
            extra_meta["original_filename"] = getattr(attachment, "name", "")
            extra_meta["content_type"] = getattr(attachment, "content_type", "") or ""
            extra_meta["file_size_bytes"] = int(getattr(attachment, "size", 0) or 0)

        artifact = EvidenceArtifact.objects.create(
            institution=membership.institution,
            user=request.user,
            student=student,
            **validated,
            **extra_meta,
        )

        # Link claimed skills to competency records + taxonomy + history
        for raw_skill in artifact.claimed_skills:
            skill_name = raw_skill.strip()
            if not skill_name:
                continue
            taxonomy_item = CompetencyTaxonomy.objects.filter(
                institution=membership.institution,
                skill_name__iexact=skill_name,
            ).first()
            comp, created = SkillCompetency.objects.get_or_create(
                institution=membership.institution,
                student=student,
                skill_name=skill_name,
                defaults={
                    "user": request.user,
                    "taxonomy_item": taxonomy_item,
                    "category": taxonomy_item.category if taxonomy_item else "Engineering",
                    "claimed_level": SkillCompetency.Proficiency.INTERMEDIATE,
                    "verification_state": SkillCompetency.VerificationState.CLAIMED,
                    "confidence_score": 35,
                },
            )
            comp.evidence_artifacts.add(artifact)
            if created:
                CompetencyHistory.objects.create(
                    institution=membership.institution,
                    user=request.user,
                    competency=comp,
                    actor=request.user,
                    actor_type="user",
                    previous_state="",
                    new_state=comp.verification_state,
                    confidence_score=comp.confidence_score,
                    rationale=f"Linked to newly submitted evidence '{artifact.title}'.",
                    evidence_ids=[str(artifact.id)],
                )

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
                "has_attachment": bool(artifact.attachment),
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
    """Invokes LangGraph Evidence Intelligence + Competency Verification nodes (advisory only)."""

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
            missing = []
            if not artifact.source_url and not artifact.attachment:
                missing.append("Missing verifiable repository URL or proof attachment.")
            if len(artifact.summary.strip()) < 40:
                missing.append("Artifact technical summary is brief (<40 chars).")
            agent_result = {
                "source": "core-api-deterministic-fallback",
                "inference_mode": "deterministic_dev_adapter",
                "detected_signals": artifact.claimed_skills,
                "suggested_confidence": 65 if (artifact.source_url or artifact.attachment) else 45,
                "inferred_level": "intermediate",
                "missing_metadata": missing,
                "summary": (
                    "Agent API unreachable; recorded deterministic local signal check "
                    "based on submitted summary and source URI."
                ),
                "requires_human_approval": True,
            }

        suggested_conf = int(agent_result.get("suggested_confidence", 50))
        missing_meta = list(agent_result.get("missing_metadata", []))
        inferred_level = agent_result.get("inferred_level", "intermediate")

        artifact.ai_analysis_notes = agent_result
        artifact.ai_confidence_score = suggested_conf
        artifact.missing_metadata = missing_meta
        if artifact.verification_status == EvidenceArtifact.VerificationStatus.SUBMITTED:
            artifact.verification_status = EvidenceArtifact.VerificationStatus.ANALYZED
        artifact.save(
            update_fields=[
                "ai_analysis_notes",
                "ai_confidence_score",
                "missing_metadata",
                "verification_status",
                "updated_at",
            ]
        )

        # Update linked competencies with AI-inferred signals WITHOUT auto-verifying
        for comp in artifact.competencies.all():
            prev_state = comp.verification_state
            comp.ai_inferred_level = inferred_level
            comp.ai_confidence_score = suggested_conf
            comp.ai_rationale = {
                "source": agent_result.get("source"),
                "inference_mode": agent_result.get("inference_mode", "deterministic_dev_adapter"),
                "summary": agent_result.get("summary", ""),
                "requires_human_approval": True,
            }
            if comp.verification_state == SkillCompetency.VerificationState.CLAIMED:
                comp.verification_state = SkillCompetency.VerificationState.AI_INFERRED
                comp.confidence_score = max(comp.confidence_score, suggested_conf)
            comp.save()
            CompetencyHistory.objects.create(
                institution=membership.institution,
                user=artifact.user,
                competency=comp,
                actor=request.user,
                actor_type="agent",
                previous_state=prev_state,
                new_state=comp.verification_state,
                confidence_score=comp.ai_confidence_score,
                rationale="AI advisory competency signal evaluation (human verification still pending).",
                evidence_ids=[str(artifact.id)],
            )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            actor_type=AuditEvent.ActorType.AGENT,
            action="evidence.analyzed",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Analyzed evidence: {artifact.title} (advisory confidence {suggested_conf}%)",
            payload={
                "requires_human_approval": True,
                "inference_mode": agent_result.get("inference_mode", "deterministic_dev_adapter"),
            },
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
        rejection_reason = serializer.validated_data["rejection_reason"]

        artifact.verification_status = new_status
        artifact.verified_by = request.user
        artifact.verified_at = timezone.now()
        if new_status in (
            EvidenceArtifact.VerificationStatus.FLAGGED,
            EvidenceArtifact.VerificationStatus.REJECTED,
        ):
            artifact.rejection_reason = rejection_reason or notes
        elif new_status == EvidenceArtifact.VerificationStatus.VERIFIED:
            artifact.rejection_reason = ""
        if notes:
            merged = dict(artifact.ai_analysis_notes or {})
            merged["officer_review_notes"] = notes
            artifact.ai_analysis_notes = merged
        artifact.save()

        if new_status == EvidenceArtifact.VerificationStatus.VERIFIED:
            for comp in artifact.competencies.all():
                prev = comp.verification_state
                comp.verification_state = SkillCompetency.VerificationState.VERIFIED
                comp.verified_level = comp.verified_level or comp.claimed_level
                comp.confidence_score = max(comp.confidence_score, 85)
                comp.verified_by = request.user
                comp.save()
                CompetencyHistory.objects.create(
                    institution=membership.institution,
                    user=artifact.user,
                    competency=comp,
                    actor=request.user,
                    actor_type="user",
                    previous_state=prev,
                    new_state=comp.verification_state,
                    confidence_score=comp.confidence_score,
                    rationale=notes or f"Verified via evidence artifact '{artifact.title}'.",
                    evidence_ids=[str(artifact.id)],
                )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"evidence.{new_status}",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Officer marked '{artifact.title}' as {new_status}",
            payload={"notes": notes, "rejection_reason": artifact.rejection_reason},
        )
        return Response(self.serializer_class(artifact).data)
