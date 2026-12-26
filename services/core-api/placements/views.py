from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from competencies.models import SkillCompetency
from config.agent_client import call_agent_endpoint
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import DriveApplication, PlacementDrive
from .serializers import (
    DriveApplicationSerializer,
    HumanDecisionSerializer,
    PlacementDriveCreateSerializer,
    PlacementDriveSerializer,
    PlacementDriveUpdateSerializer,
)


class PlacementDriveListCreateView(TenantScopedViewMixin, APIView):
    """Lists institution drives or creates a new drive (T&P Officer or Recruiter)."""

    serializer_class = PlacementDriveSerializer
    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("placement.drive.view")]

    @extend_schema(
        operation_id="v1_placements_drives_list",
        responses=PlacementDriveSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        drives = PlacementDrive.objects.filter(
            institution_id=membership.institution_id
        ).prefetch_related("applications")
        if membership.role == MembershipRole.RECRUITER:
            drives = drives.filter(
                Q(is_recruiter_visible=True) | Q(created_by=request.user)
            )
        return Response(self.serializer_class(drives, many=True).data)

    @extend_schema(
        operation_id="v1_placements_drives_create",
        request=PlacementDriveCreateSerializer,
        responses={201: PlacementDriveSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        can_manage = role_has_permission(
            membership.role, "placement.drive.manage"
        ) or role_has_permission(membership.role, "recruiter.job.manage")
        if not can_manage:
            raise PermissionDenied(
                "Only T&P officers or recruiters can create placement drives."
            )

        serializer = PlacementDriveCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        drive = PlacementDrive.objects.create(
            institution=membership.institution,
            created_by=request.user,
            **serializer.validated_data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="placement.drive_created",
            entity_type="PlacementDrive",
            entity_id=str(drive.id),
            summary=f"Created placement drive: {drive.company_name} — {drive.role_title}",
            payload={"required_skills": drive.required_skills},
        )
        return Response(
            self.serializer_class(drive).data,
            status=status.HTTP_201_CREATED,
        )


class PlacementDriveDetailView(TenantScopedViewMixin, APIView):
    """Retrieves or updates an institution placement drive with ownership safeguards."""

    serializer_class = PlacementDriveSerializer
    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("placement.drive.view")]

    def _get_verified_drive(self, membership, drive_id) -> PlacementDrive:
        drive = get_object_or_404(
            PlacementDrive.objects.prefetch_related("applications"),
            id=drive_id,
        )
        self.check_object_permissions(self.request, drive)
        if (
            membership.role == MembershipRole.RECRUITER
            and not drive.is_recruiter_visible
            and drive.created_by_id != self.request.user.id
        ):
            raise PermissionDenied("You do not have visibility for this internal drive.")
        return drive

    @extend_schema(
        operation_id="v1_placements_drives_retrieve",
        responses=PlacementDriveSerializer,
    )
    def get(self, request, institution_id, drive_id):
        membership = self.get_verified_membership()
        drive = self._get_verified_drive(membership, drive_id)
        return Response(self.serializer_class(drive).data)

    @extend_schema(
        operation_id="v1_placements_drives_partial_update",
        request=PlacementDriveUpdateSerializer,
        responses=PlacementDriveSerializer,
    )
    def patch(self, request, institution_id, drive_id):
        membership = self.get_verified_membership()
        drive = self._get_verified_drive(membership, drive_id)

        if role_has_permission(membership.role, "placement.drive.manage"):
            pass
        elif role_has_permission(membership.role, "recruiter.job.manage"):
            if drive.created_by_id != request.user.id:
                raise PermissionDenied(
                    "Recruiters can only edit or close placement drives they created."
                )
        else:
            raise PermissionDenied(
                "You do not have permission to modify placement drives."
            )

        serializer = PlacementDriveUpdateSerializer(
            drive, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="placement.drive_updated",
            entity_type="PlacementDrive",
            entity_id=str(drive.id),
            summary=f"Updated placement drive: {drive.company_name} — {drive.role_title} ({drive.status})",
        )
        return Response(self.serializer_class(drive).data)


class DriveApplyView(TenantScopedViewMixin, APIView):
    """Student applies to an open placement drive within their verified institution."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("placement.application.apply"),
    ]
    serializer_class = DriveApplicationSerializer

    @extend_schema(
        operation_id="v1_placements_drive_apply",
        request=None,
        responses={201: DriveApplicationSerializer, 200: DriveApplicationSerializer},
    )
    def post(self, request, institution_id, drive_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            return Response(
                {"detail": "Only student members can apply to placement drives."},
                status=status.HTTP_403_FORBIDDEN,
            )
        drive = get_object_or_404(
            PlacementDrive,
            id=drive_id,
            institution_id=membership.institution_id,
            status=PlacementDrive.Status.OPEN,
        )
        student = get_object_or_404(
            StudentProfile,
            institution_id=membership.institution_id,
            user=request.user,
        )
        application, created = DriveApplication.objects.get_or_create(
            drive=drive,
            student=student,
            defaults={
                "institution": membership.institution,
                "user": request.user,
            },
        )
        if created:
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="placement.applied",
                entity_type="DriveApplication",
                entity_id=str(application.id),
                summary=f"Applied to {drive.company_name} — {drive.role_title}",
            )
        return Response(
            self.serializer_class(application).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class DriveApplicationsListView(TenantScopedViewMixin, APIView):
    """Lists role-scoped applications for a drive (or all institution applications)."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("placement.application.view"),
    ]
    serializer_class = DriveApplicationSerializer
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "human_decision": DriveApplication.HumanDecision.APPROVED,
    }

    @extend_schema(
        operation_id="v1_placements_applications_list",
        responses=DriveApplicationSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = DriveApplication.objects.select_related(
            "drive", "student", "student__user", "decided_by"
        )
        drive_id = request.query_params.get("drive_id")
        if drive_id:
            qs = qs.filter(drive_id=drive_id)
        if membership.role == MembershipRole.RECRUITER:
            qs = qs.filter(
                Q(drive__is_recruiter_visible=True) | Q(drive__created_by=request.user)
            )
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)


class DriveAdvisoryShortlistView(TenantScopedViewMixin, APIView):
    """Computes AI advisory shortlist scores without modifying human_decision."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("placement.application.shortlist"),
    ]
    serializer_class = DriveApplicationSerializer

    @extend_schema(
        operation_id="v1_placements_drive_shortlist",
        request=None,
        responses=DriveApplicationSerializer(many=True),
    )
    def post(self, request, institution_id, drive_id):
        membership = self.get_verified_membership()
        drive = get_object_or_404(
            PlacementDrive,
            id=drive_id,
            institution_id=membership.institution_id,
        )
        applications = list(
            DriveApplication.objects.filter(
                drive=drive,
                institution_id=membership.institution_id,
            ).select_related("student", "student__user")
        )

        for app in applications:
            skills = list(
                SkillCompetency.objects.filter(
                    institution_id=membership.institution_id,
                    student=app.student,
                ).values("skill_name", "verification_state", "confidence_score")
            )
            agent_res = call_agent_endpoint(
                "/api/v1/orchestration/advisory-shortlist",
                {
                    "tenant_id": str(membership.institution_id),
                    "student_id": str(app.student_id),
                    "drive_role": drive.role_title,
                    "required_skills": drive.required_skills,
                    "min_cgpa": float(drive.min_cgpa),
                    "student_cgpa": float(app.student.cgpa),
                    "student_skills": skills,
                },
            )
            if agent_res is None:
                verified_names = {
                    s["skill_name"].lower(): s["confidence_score"]
                    for s in skills
                    if s["verification_state"] == SkillCompetency.VerificationState.VERIFIED
                }
                req = drive.required_skills or []
                matched = [r for r in req if r.lower() in verified_names]
                skill_pct = (len(matched) / max(len(req), 1)) * 80
                cgpa_bonus = 20 if app.student.cgpa >= drive.min_cgpa else 5
                score = min(100, int(round(skill_pct + cgpa_bonus)))
                agent_res = {
                    "advisory_score": score,
                    "matched_verified_skills": matched,
                    "cgpa_meets_threshold": app.student.cgpa >= drive.min_cgpa,
                    "requires_human_approval": True,
                    "final_decision_authority": "human_placement_officer",
                }
            app.ai_advisory_score = int(agent_res.get("advisory_score", 0))
            app.ai_advisory_rationale = agent_res
            # Never auto-approve or auto-reject: human_decision stays intact.
            app.save(update_fields=["ai_advisory_score", "ai_advisory_rationale", "updated_at"])

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            actor_type=AuditEvent.ActorType.AGENT,
            action="placement.advisory_shortlist_generated",
            entity_type="PlacementDrive",
            entity_id=str(drive.id),
            summary=f"Generated advisory shortlist scores for {len(applications)} applicant(s)",
            payload={"requires_human_approval": True},
        )
        refreshed = DriveApplication.objects.filter(
            drive=drive,
            institution_id=membership.institution_id,
        ).select_related("drive", "student", "student__user", "decided_by")
        return Response(self.serializer_class(refreshed, many=True).data)


class HumanPlacementDecisionView(TenantScopedViewMixin, APIView):
    """Authoritative Human-in-the-Loop placement eligibility approval gate."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("placement.application.review"),
    ]
    serializer_class = DriveApplicationSerializer

    @extend_schema(
        operation_id="v1_placements_human_decision",
        request=HumanDecisionSerializer,
        responses=DriveApplicationSerializer,
    )
    def post(self, request, institution_id, application_id):
        membership = self.get_verified_membership()
        application = get_object_or_404(
            DriveApplication.objects.select_related(
                "drive", "student", "student__user"
            ),
            id=application_id,
        )
        self.check_object_permissions(request, application)

        serializer = HumanDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        application.human_decision = data["human_decision"]
        application.decision_reason = data["decision_reason"]
        application.decided_by = request.user
        application.decided_at = timezone.now()
        application.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"placement.human_{application.human_decision}",
            entity_type="DriveApplication",
            entity_id=str(application.id),
            summary=(
                f"Officer {application.human_decision} {application.student.enrollment_number} "
                f"for {application.drive.company_name} ({application.drive.role_title})"
            ),
            payload={
                "ai_advisory_score": application.ai_advisory_score,
                "human_decision": application.human_decision,
                "decision_reason": application.decision_reason,
            },
        )
        return Response(self.serializer_class(application).data)


class JobAnalysisRequestSerializer(serializers.Serializer):
    role_title = serializers.CharField(max_length=160)
    description = serializers.CharField(min_length=10)


class JobAnalysisResponseSerializer(serializers.Serializer):
    role_title = serializers.CharField()
    extracted_skills = serializers.ListField(child=serializers.CharField())
    demand_summary = serializers.CharField()
    inference_mode = serializers.CharField()


class JobAnalysisView(TenantScopedViewMixin, APIView):
    """Calls Agent 3 (Industry Intelligence) to extract normalized skills from a JD."""

    permission_classes = [IsAuthenticated]
    serializer_class = JobAnalysisResponseSerializer

    @extend_schema(
        operation_id="v1_placements_analyze_jd",
        request=JobAnalysisRequestSerializer,
        responses=JobAnalysisResponseSerializer,
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        if not (
            role_has_permission(membership.role, "placement.drive.manage")
            or role_has_permission(membership.role, "recruiter.job.manage")
        ):
            raise PermissionDenied(
                "Only T&P officers or recruiters can run job description intelligence."
            )

        serializer = JobAnalysisRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        agent_res = call_agent_endpoint(
            "/api/v1/orchestration/analyze-job",
            {
                "tenant_id": str(membership.institution_id),
                "role_title": data["role_title"],
                "description": data["description"],
            },
        )
        if agent_res is None:
            text_lower = f"{data['role_title']} {data['description']}".lower()
            candidates = [
                "Python",
                "Django",
                "FastAPI",
                "PostgreSQL",
                "TypeScript",
                "React",
                "Next.js",
                "Flutter",
                "Testing",
                "System Design",
                "RBAC",
                "SQL",
            ]
            extracted = [s for s in candidates if s.lower() in text_lower] or [
                "Python",
                "PostgreSQL",
                "Testing",
            ]
            agent_res = {
                "role_title": data["role_title"],
                "extracted_skills": extracted,
                "demand_summary": f"Extracted {len(extracted)} competency benchmarks from job description.",
                "inference_mode": "deterministic_dev_adapter",
            }
        return Response(agent_res)
