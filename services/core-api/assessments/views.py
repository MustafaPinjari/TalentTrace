from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from competencies.models import CompetencyHistory, SkillCompetency
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import AssessmentAttempt, PracticalAssessment
from .serializers import (
    AssessmentAttemptSerializer,
    AssessmentReviewSerializer,
    AssessmentSubmitSerializer,
    PracticalAssessmentCreateSerializer,
    PracticalAssessmentSerializer,
)


class PracticalAssessmentListCreateView(TenantScopedViewMixin, APIView):
    """Lists active practical assessments or creates one (staff only)."""

    permission_by_method = {
        "GET": "assessment.view",
        "POST": "assessment.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = PracticalAssessmentSerializer

    @extend_schema(
        operation_id="v1_assessments_list",
        responses=PracticalAssessmentSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        items = PracticalAssessment.objects.filter(
            institution_id=membership.institution_id,
            is_active=True,
        ).prefetch_related("questions")
        return Response(self.serializer_class(items, many=True).data)

    @extend_schema(
        operation_id="v1_assessments_create",
        request=PracticalAssessmentCreateSerializer,
        responses={201: PracticalAssessmentSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = PracticalAssessmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assessment = PracticalAssessment.objects.create(
            institution=membership.institution,
            created_by=request.user,
            **serializer.validated_data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.created",
            entity_type="PracticalAssessment",
            entity_id=str(assessment.id),
            summary=f"Created practical assessment: {assessment.title}",
        )
        return Response(
            self.serializer_class(assessment).data,
            status=status.HTTP_201_CREATED,
        )


class AssessmentAttemptListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped assessment attempts or submits a student solution."""

    permission_by_method = {
        "GET": "assessment.view",
        "POST": "assessment.attempt.submit",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = AssessmentAttemptSerializer
    recruiter_filter = {"student__is_recruiter_visible": True, "status": AssessmentAttempt.Status.PASSED}

    @extend_schema(
        operation_id="v1_assessment_attempts_list",
        responses=AssessmentAttemptSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = AssessmentAttempt.objects.select_related(
            "assessment", "student", "student__user", "reviewed_by"
        )
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_assessment_attempts_submit",
        request=AssessmentSubmitSerializer,
        responses={201: AssessmentAttemptSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            return Response(
                {"detail": "Only student members can submit assessment attempts."},
                status=status.HTTP_403_FORBIDDEN,
            )

        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = AssessmentSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        assessment = get_object_or_404(
            PracticalAssessment,
            id=data["assessment_id"],
            institution_id=membership.institution_id,
            is_active=True,
        )
        attempt = AssessmentAttempt.objects.create(
            institution=membership.institution,
            assessment=assessment,
            user=request.user,
            student=student,
            submission_url=data["submission_url"],
            submission_notes=data["submission_notes"],
            submitted_answers=data.get("submitted_answers", {}),
            execution_mode="manual_review",
            status=AssessmentAttempt.Status.SUBMITTED,
            submitted_at=timezone.now(),
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.submitted",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            summary=f"Submitted attempt for '{assessment.title}'",
        )
        return Response(
            self.serializer_class(attempt).data,
            status=status.HTTP_201_CREATED,
        )


class AssessmentAttemptReviewView(TenantScopedViewMixin, APIView):
    """T&P Officer review of a student practical assessment attempt."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("assessment.attempt.review"),
    ]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(
        operation_id="v1_assessment_attempts_review",
        request=AssessmentReviewSerializer,
        responses=AssessmentAttemptSerializer,
    )
    def post(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        attempt = get_object_or_404(
            AssessmentAttempt.objects.select_related("assessment", "student", "student__user"),
            id=attempt_id,
        )
        self.check_object_permissions(request, attempt)

        serializer = AssessmentReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        attempt.status = data["status"]
        attempt.score = data["score"]
        attempt.evaluator_notes = data["evaluator_notes"]
        attempt.reviewed_by = request.user
        attempt.save()

        if attempt.status == AssessmentAttempt.Status.PASSED:
            comp, _ = SkillCompetency.objects.get_or_create(
                institution=membership.institution,
                student=attempt.student,
                skill_name=attempt.assessment.target_skill,
                defaults={
                    "user": attempt.user,
                    "claimed_level": SkillCompetency.Proficiency.INTERMEDIATE,
                },
            )
            prev_state = comp.verification_state
            comp.verification_state = SkillCompetency.VerificationState.VERIFIED
            comp.verified_level = comp.verified_level or comp.claimed_level
            comp.confidence_score = max(comp.confidence_score, attempt.score)
            comp.verified_by = request.user
            comp.save()
            CompetencyHistory.objects.create(
                institution=membership.institution,
                user=attempt.user,
                competency=comp,
                actor=request.user,
                actor_type="user",
                previous_state=prev_state,
                new_state=comp.verification_state,
                confidence_score=comp.confidence_score,
                rationale=f"Passed practical assessment '{attempt.assessment.title}' ({attempt.score}/100).",
            )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"assessment.{attempt.status}",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            summary=f"Reviewed '{attempt.assessment.title}': {attempt.status} ({attempt.score}/100)",
            payload={"score": attempt.score},
        )
        return Response(self.serializer_class(attempt).data)
