import uuid

from django.db import connection, transaction
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from assessments.engine import assign_challenge_for_skill
from assessments.models import AssessmentAssignment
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

from .models import EvidenceArtifact, EvidenceRevision
from .serializers import (
    EvidenceArtifactSerializer,
    EvidenceCreateSerializer,
    EvidenceRevisionSerializer,
    EvidenceUpdateSerializer,
    EvidenceVerifySerializer,
)
from .validators import sanitize_uploaded_filename

_ALLOWED_ORDERINGS = {
    "created_at",
    "-created_at",
    "updated_at",
    "-updated_at",
    "version",
    "-version",
    "title",
    "-title",
}


class EvidencePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def _sync_claimed_skills_to_competencies(
    *,
    institution,
    student: StudentProfile,
    user,
    artifact: EvidenceArtifact,
) -> None:
    """Link artifact claimed_skills to SkillCompetency + CompetencyHistory without auto-verifying."""
    for raw_skill in artifact.claimed_skills or []:
        skill_name = raw_skill.strip()
        if not skill_name:
            continue
        taxonomy_item = CompetencyTaxonomy.objects.filter(
            institution=institution,
            skill_name__iexact=skill_name,
        ).first()
        comp, created = SkillCompetency.objects.get_or_create(
            institution=institution,
            student=student,
            skill_name=skill_name,
            defaults={
                "user": user,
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
                institution=institution,
                user=user,
                competency=comp,
                actor=user,
                actor_type="user",
                previous_state="",
                new_state=comp.verification_state,
                confidence_score=comp.confidence_score,
                rationale=f"Linked to submitted evidence '{artifact.title}'.",
                evidence_ids=[str(artifact.id)],
            )


def _assert_recruiter_evidence_allowed(membership, artifact: EvidenceArtifact) -> None:
    if membership.role == MembershipRole.RECRUITER and (
        not artifact.is_recruiter_visible
        or artifact.verification_status != EvidenceArtifact.VerificationStatus.VERIFIED
    ):
        raise PermissionDenied(
            "Evidence is not verified and consented for recruiter viewing."
        )


def _extract_attachment_metadata(attachment) -> dict:
    if attachment is None:
        return {}
    return {
        "original_filename": sanitize_uploaded_filename(getattr(attachment, "name", "")),
        "content_type": getattr(attachment, "content_type", "") or "",
        "file_size_bytes": int(getattr(attachment, "size", 0) or 0),
    }


class EvidenceListCreateView(TenantScopedViewMixin, APIView):
    """Lists filtered/paginated role-scoped evidence or submits new student evidence."""

    permission_by_method = {
        "GET": "evidence.view",
        "POST": "evidence.submit",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    serializer_class = EvidenceArtifactSerializer
    recruiter_filter = {
        "is_archived": False,
        "student__is_recruiter_visible": True,
        "student__status": StudentProfile.Status.ACTIVE,
        "verification_status": EvidenceArtifact.VerificationStatus.VERIFIED,
    }

    @extend_schema(
        operation_id="v1_evidence_list",
        responses=EvidenceArtifactSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = EvidenceArtifact.objects.select_related(
            "student", "student__user", "institution", "verified_by"
        )
        scoped = self.scope_queryset(qs)

        include_archived = request.query_params.get("include_archived") == "true"
        if membership.role == MembershipRole.RECRUITER or not include_archived:
            scoped = scoped.filter(is_archived=False)

        q = (request.query_params.get("q") or "").strip()
        if q:
            scoped = scoped.filter(Q(title__icontains=q) | Q(summary__icontains=q))

        kind_param = request.query_params.get("kind")
        if kind_param:
            if kind_param not in EvidenceArtifact.Kind.values:
                raise ValidationError({"kind": "Unsupported evidence kind filter."})
            scoped = scoped.filter(kind=kind_param)

        status_param = request.query_params.get("verification_status")
        if status_param:
            if status_param not in EvidenceArtifact.VerificationStatus.values:
                raise ValidationError(
                    {"verification_status": "Unsupported verification status filter."}
                )
            if (
                membership.role == MembershipRole.RECRUITER
                and status_param != EvidenceArtifact.VerificationStatus.VERIFIED
            ):
                scoped = scoped.none()
            else:
                scoped = scoped.filter(verification_status=status_param)

        student_id_raw = request.query_params.get("student_id")
        if student_id_raw:
            try:
                student_uuid = uuid.UUID(str(student_id_raw))
            except ValueError as exc:
                raise ValidationError({"student_id": "Invalid student UUID."}) from exc
            scoped = scoped.filter(student_id=student_uuid)

        ordering = request.query_params.get("ordering")
        if ordering:
            if ordering not in _ALLOWED_ORDERINGS:
                raise ValidationError({"ordering": "Unsupported ordering field."})
            scoped = scoped.order_by(ordering)

        tag_param = (request.query_params.get("tag") or "").strip()
        if tag_param:
            if connection.vendor == "postgresql":
                scoped = scoped.filter(tags__contains=[tag_param])
            else:
                # SQLite JSONField list lookup compatibility fallback
                matching_ids = [
                    item.id
                    for item in scoped
                    if tag_param.lower() in [str(t).lower() for t in (item.tags or [])]
                ]
                scoped = scoped.filter(id__in=matching_ids)

        if "page" in request.query_params or "page_size" in request.query_params:
            paginator = EvidencePagination()
            page = paginator.paginate_queryset(scoped, request, view=self)
            serializer = self.serializer_class(page, many=True)
            return paginator.get_paginated_response(serializer.data)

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
        extra_meta = _extract_attachment_metadata(validated.get("attachment"))

        with transaction.atomic():
            artifact = EvidenceArtifact.objects.create(
                institution=membership.institution,
                user=request.user,
                student=student,
                **validated,
                **extra_meta,
            )
            if artifact.attachment:
                from .malware import scan_evidence_artifact_or_revision

                scan_evidence_artifact_or_revision(artifact)
            else:
                artifact.scan_status = "clean"
                artifact.scan_engine = "no_attachment"
                artifact.save(update_fields=["scan_status", "scan_engine", "updated_at"])
            _sync_claimed_skills_to_competencies(
                institution=membership.institution,
                student=student,
                user=request.user,
                artifact=artifact,
            )
            if artifact.kind == EvidenceArtifact.Kind.CERTIFICATE:
                for raw_skill in artifact.claimed_skills or []:
                    skill_clean = (raw_skill or "").strip()
                    if not skill_clean:
                        continue
                    comp = SkillCompetency.objects.filter(
                        institution=membership.institution,
                        student=student,
                        skill_name__iexact=skill_clean,
                    ).first()
                    assign_challenge_for_skill(
                        institution=membership.institution,
                        student=student,
                        user=request.user,
                        competency=comp,
                        evidence_artifact=artifact,
                        target_skill=skill_clean,
                        trigger_reason=AssessmentAssignment.TriggerReason.CERTIFICATE_UPLOAD,
                        created_by=request.user,
                    )
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="evidence.submitted",
                entity_type="EvidenceArtifact",
                entity_id=str(artifact.id),
                summary=f"Submitted {artifact.kind}: {artifact.title}",
                payload={
                    "version": artifact.version,
                    "file_sha256": artifact.file_sha256,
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
    """Retrieves, updates non-finalized draft, or soft-archives an evidence artifact."""

    parser_classes = [JSONParser, MultiPartParser, FormParser]
    serializer_class = EvidenceArtifactSerializer

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsAuthenticated(), HasPermissionCode.for_code("evidence.submit")()]
        return [IsAuthenticated(), HasPermissionCode.for_code("evidence.view")()]

    def _get_artifact(self, request, membership, evidence_id) -> EvidenceArtifact:
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related(
                "student", "student__user", "institution", "verified_by"
            ),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        return artifact

    @extend_schema(
        operation_id="v1_evidence_retrieve",
        responses=EvidenceArtifactSerializer,
    )
    def get(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = self._get_artifact(request, membership, evidence_id)
        _assert_recruiter_evidence_allowed(membership, artifact)
        return Response(self.serializer_class(artifact).data)

    @extend_schema(
        operation_id="v1_evidence_partial_update",
        request=EvidenceUpdateSerializer,
        responses=EvidenceArtifactSerializer,
    )
    def patch(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = self._get_artifact(request, membership, evidence_id)
        if artifact.user_id != request.user.id:
            raise PermissionDenied("Only the owning student can modify this evidence artifact.")
        if artifact.is_archived:
            return Response(
                {"detail": "Archived evidence artifacts cannot be edited."},
                status=status.HTTP_409_CONFLICT,
            )
        if artifact.verification_status in (
            EvidenceArtifact.VerificationStatus.VERIFIED,
            EvidenceArtifact.VerificationStatus.REJECTED,
        ):
            return Response(
                {
                    "detail": (
                        "Verified or rejected evidence cannot be modified in place. "
                        "Use /resubmit/ for versioned resubmissions."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        serializer = EvidenceUpdateSerializer(artifact, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)

        with transaction.atomic():
            if "attachment" in validated:
                new_file = validated["attachment"]
                if new_file is not None:
                    for key, value in _extract_attachment_metadata(new_file).items():
                        setattr(artifact, key, value)
                else:
                    artifact.original_filename = ""
                    artifact.content_type = ""
                    artifact.file_size_bytes = 0
                    artifact.file_sha256 = ""

            for field, value in validated.items():
                setattr(artifact, field, value)
            artifact.save()

            if "attachment" in validated:
                if artifact.attachment:
                    from .malware import scan_evidence_artifact_or_revision

                    scan_evidence_artifact_or_revision(artifact)
                else:
                    artifact.scan_status = "clean"
                    artifact.scan_engine = "no_attachment"
                    artifact.save(update_fields=["scan_status", "scan_engine", "updated_at"])

            if "claimed_skills" in validated:
                _sync_claimed_skills_to_competencies(
                    institution=membership.institution,
                    student=artifact.student,
                    user=request.user,
                    artifact=artifact,
                )

            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="evidence.updated",
                entity_type="EvidenceArtifact",
                entity_id=str(artifact.id),
                summary=f"Updated draft evidence '{artifact.title}' (v{artifact.version})",
                payload={
                    "version": artifact.version,
                    "file_sha256": artifact.file_sha256,
                },
            )
        return Response(self.serializer_class(artifact).data)

    @extend_schema(
        operation_id="v1_evidence_delete",
        responses={204: None},
    )
    def delete(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = self._get_artifact(request, membership, evidence_id)
        if artifact.user_id != request.user.id:
            raise PermissionDenied("Only the owning student can archive this evidence artifact.")
        if artifact.verification_status == EvidenceArtifact.VerificationStatus.VERIFIED:
            return Response(
                {"detail": "Verified evidence artifacts cannot be deleted or archived."},
                status=status.HTTP_409_CONFLICT,
            )

        if not artifact.is_archived:
            artifact.is_archived = True
            artifact.archived_at = timezone.now()
            artifact.save(update_fields=["is_archived", "archived_at", "updated_at"])
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="evidence.archived",
                entity_type="EvidenceArtifact",
                entity_id=str(artifact.id),
                summary=f"Soft-archived evidence '{artifact.title}' (v{artifact.version})",
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class EvidenceResubmitView(TenantScopedViewMixin, APIView):
    """Creates an immutable EvidenceRevision snapshot and advances artifact to next version."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.submit")]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    serializer_class = EvidenceArtifactSerializer

    @extend_schema(
        operation_id="v1_evidence_resubmit",
        request=EvidenceUpdateSerializer,
        responses=EvidenceArtifactSerializer,
    )
    def post(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user", "institution"),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        if artifact.user_id != request.user.id:
            raise PermissionDenied("Only the owning student can resubmit this evidence artifact.")
        if artifact.is_archived:
            return Response(
                {"detail": "Archived evidence artifacts cannot be resubmitted."},
                status=status.HTTP_409_CONFLICT,
            )
        if artifact.verification_status == EvidenceArtifact.VerificationStatus.VERIFIED:
            return Response(
                {"detail": "Verified evidence artifacts are locked and cannot be resubmitted."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = EvidenceUpdateSerializer(artifact, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)

        with transaction.atomic():
            prev_version = artifact.version
            revision = artifact.snapshot_revision(submitted_by=request.user)

            if "attachment" in validated:
                new_file = validated["attachment"]
                if new_file is not None:
                    for key, value in _extract_attachment_metadata(new_file).items():
                        setattr(artifact, key, value)
                else:
                    artifact.original_filename = ""
                    artifact.content_type = ""
                    artifact.file_size_bytes = 0
                    artifact.file_sha256 = ""

            for field, value in validated.items():
                setattr(artifact, field, value)

            artifact.version = prev_version + 1
            artifact.verification_status = EvidenceArtifact.VerificationStatus.SUBMITTED
            artifact.rejection_reason = ""
            artifact.verified_by = None
            artifact.verified_at = None
            artifact.resubmitted_at = timezone.now()
            artifact.save()
            if artifact.attachment:
                from .malware import scan_evidence_artifact_or_revision

                scan_evidence_artifact_or_revision(artifact)
            _sync_claimed_skills_to_competencies(
                institution=membership.institution,
                student=artifact.student,
                user=request.user,
                artifact=artifact,
            )

            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="evidence.resubmitted",
                entity_type="EvidenceArtifact",
                entity_id=str(artifact.id),
                summary=f"Resubmitted '{artifact.title}' (v{prev_version} -> v{artifact.version})",
                payload={
                    "previous_version": prev_version,
                    "new_version": artifact.version,
                    "revision_id": str(revision.id),
                    "file_sha256": artifact.file_sha256,
                },
            )

        return Response(self.serializer_class(artifact).data)


class EvidenceRevisionListView(TenantScopedViewMixin, APIView):
    """Lists immutable version history for an evidence artifact respecting consent & verification."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.view")]
    serializer_class = EvidenceRevisionSerializer

    @extend_schema(
        operation_id="v1_evidence_revisions_list",
        responses=EvidenceRevisionSerializer(many=True),
    )
    def get(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user"),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        _assert_recruiter_evidence_allowed(membership, artifact)

        revisions = EvidenceRevision.objects.filter(
            institution_id=membership.institution_id,
            evidence=artifact,
        ).select_related("submitted_by")
        if membership.role == MembershipRole.RECRUITER:
            revisions = revisions.filter(
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED
            )
        return Response(self.serializer_class(revisions, many=True).data)


class EvidenceDownloadView(TenantScopedViewMixin, APIView):
    """Authenticated, consent-aware streaming download endpoint with security headers."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.view")]
    serializer_class = EvidenceArtifactSerializer

    @extend_schema(
        operation_id="v1_evidence_download",
        responses={200: bytes},
    )
    def get(self, request, institution_id, evidence_id):
        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user", "institution"),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        _assert_recruiter_evidence_allowed(membership, artifact)

        version_param = request.query_params.get("version")
        target_file = artifact.attachment
        download_name = artifact.original_filename or "evidence_attachment"
        target_sha = artifact.file_sha256
        resolved_version = artifact.version

        if version_param is not None:
            try:
                version_int = int(version_param)
            except ValueError as exc:
                raise ValidationError({"version": "Version query parameter must be an integer."}) from exc

            if version_int != artifact.version:
                revision = get_object_or_404(
                    EvidenceRevision,
                    institution_id=membership.institution_id,
                    evidence=artifact,
                    version_number=version_int,
                )
                if (
                    membership.role == MembershipRole.RECRUITER
                    and revision.verification_status
                    != EvidenceArtifact.VerificationStatus.VERIFIED
                ):
                    raise PermissionDenied(
                        "Recruiters cannot download unverified historical evidence revisions."
                    )
                target_file = revision.attachment
                download_name = revision.original_filename or f"evidence_v{version_int}"
                target_sha = revision.file_sha256
                resolved_version = version_int

        if not target_file or not target_file.name:
            return Response(
                {"detail": "No file attachment exists for the requested evidence version."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if artifact.scan_status in {"quarantined", "scanner_unavailable"}:
            return Response(
                {
                    "detail": (
                        "Attachment is quarantined by malware/signature scanner and cannot be downloaded."
                        if artifact.scan_status == "quarantined"
                        else "Malware scanner unavailable; attachment held unapproved and cannot be downloaded."
                    ),
                    "scan_engine": artifact.scan_engine,
                },
                status=423,
            )

        if target_sha and artifact.storage_backend != "s3":
            from .storage import verify_file_sha256_matches

            try:
                sha_ok, actual_sha = verify_file_sha256_matches(target_file, target_sha)
            except FileNotFoundError:
                return Response(
                    {"detail": "Attachment file is unavailable on storage."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if not sha_ok:
                AuditEvent.record(
                    institution=membership.institution,
                    actor=request.user,
                    action="evidence.integrity_mismatch",
                    entity_type="EvidenceArtifact",
                    entity_id=str(artifact.id),
                    summary=f"Blocked download of '{artifact.title}' (v{resolved_version}) due to SHA-256 mismatch",
                    payload={"expected_sha256": target_sha, "actual_sha256": actual_sha, "version": resolved_version},
                )
                return Response(
                    {"detail": "Integrity verification failed: stored attachment SHA-256 mismatch."},
                    status=status.HTTP_409_CONFLICT,
                )

        try:
            file_handle = target_file.storage.open(target_file.name, "rb")
        except FileNotFoundError:
            return Response(
                {"detail": "Attachment file is unavailable on storage."},
                status=status.HTTP_404_NOT_FOUND,
            )

        safe_name = sanitize_uploaded_filename(download_name)
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="evidence.downloaded",
            entity_type="EvidenceArtifact",
            entity_id=str(artifact.id),
            summary=f"Downloaded '{safe_name}' (v{resolved_version})",
            payload={"version": resolved_version, "file_sha256": target_sha},
        )

        response = FileResponse(file_handle, as_attachment=True, filename=safe_name)
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store, private"
        response["Content-Security-Policy"] = "sandbox"
        return response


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
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        if artifact.is_archived:
            return Response(
                {"detail": "Archived evidence artifacts cannot be analyzed."},
                status=status.HTTP_409_CONFLICT,
            )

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
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        if artifact.is_archived:
            return Response(
                {"detail": "Archived evidence artifacts cannot be verified."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = EvidenceVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["verification_status"]
        if new_status == EvidenceArtifact.VerificationStatus.VERIFIED and artifact.scan_status in {
            "quarantined",
            "scanner_unavailable",
        }:
            return Response(
                {
                    "detail": f"Cannot verify evidence while malware scan status is '{artifact.scan_status}'.",
                },
                status=status.HTTP_409_CONFLICT,
            )
        if (
            new_status == EvidenceArtifact.VerificationStatus.VERIFIED
            and artifact.attachment
            and artifact.attachment.name
            and artifact.file_sha256
            and artifact.storage_backend != "s3"
        ):
            from .storage import verify_file_sha256_matches

            try:
                sha_ok, _ = verify_file_sha256_matches(artifact.attachment, artifact.file_sha256)
            except FileNotFoundError:
                sha_ok = False
            if not sha_ok:
                return Response(
                    {"detail": "Cannot verify evidence: attachment file is missing or failed SHA-256 integrity check."},
                    status=status.HTTP_409_CONFLICT,
                )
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
            from badges.engine import evaluate_badges_for_student

            evaluate_badges_for_student(
                institution=membership.institution,
                student=artifact.student,
                actor=request.user,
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


class EvidenceSignedUrlView(TenantScopedViewMixin, APIView):
    """Issues short-lived signed download URLs/tokens via configured private storage backend."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.view")]

    @extend_schema(operation_id="v1_evidence_signed_url")
    def get(self, request, institution_id, evidence_id):
        from .storage import StorageConfigurationError, resolve_storage_backend

        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user", "institution"),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        self.check_object_permissions(request, artifact)
        _assert_recruiter_evidence_allowed(membership, artifact)
        if artifact.scan_status in {"quarantined", "scanner_unavailable"}:
            return Response(
                {"detail": f"Attachments with scan status '{artifact.scan_status}' cannot be issued signed download links."},
                status=423,
            )
        if not artifact.attachment or not artifact.attachment.name:
            return Response({"detail": "No attachment exists on this artifact."}, status=status.HTTP_404_NOT_FOUND)
        if artifact.file_sha256 and artifact.storage_backend != "s3":
            from .storage import verify_file_sha256_matches

            try:
                sha_ok, _ = verify_file_sha256_matches(artifact.attachment, artifact.file_sha256)
            except FileNotFoundError:
                return Response(
                    {"detail": "Attachment file is unavailable on storage."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if not sha_ok:
                return Response(
                    {"detail": "Integrity verification failed: stored attachment SHA-256 mismatch."},
                    status=status.HTTP_409_CONFLICT,
                )

        backend = resolve_storage_backend()
        object_key = artifact.storage_object_key or backend.build_object_key(
            str(membership.institution_id),
            artifact.attachment.name,
        )
        try:
            signed_info = backend.generate_signed_download_url(
                institution_id=str(membership.institution_id),
                object_key=object_key,
                filename=sanitize_uploaded_filename(artifact.original_filename or "evidence"),
            )
        except StorageConfigurationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(signed_info)


class EvidenceScanView(TenantScopedViewMixin, APIView):
    """Runs malware & signature scan on an evidence attachment (TPO / University Admin)."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.review")]

    @extend_schema(operation_id="v1_evidence_scan")
    def post(self, request, institution_id, evidence_id):
        from .malware import scan_evidence_artifact_or_revision

        membership = self.get_verified_membership()
        artifact = get_object_or_404(
            EvidenceArtifact.objects.select_related("student", "student__user", "institution"),
            id=evidence_id,
            institution_id=membership.institution_id,
        )
        outcome = scan_evidence_artifact_or_revision(artifact)
        return Response({"artifact_id": str(artifact.id), **outcome})
