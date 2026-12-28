from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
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
from notifications.models import Notification
from notifications.service import dispatch_notification
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer
from .reports import build_csv_bytes, build_institution_reports, build_xlsx_bytes
from .serializers import (
    DriveApplicationSerializer,
    HumanDecisionSerializer,
    InterviewActionSerializer,
    InterviewRoundSerializer,
    InterviewScheduleSerializer,
    OfferActionSerializer,
    OfferCreateSerializer,
    PlacementDriveCreateSerializer,
    PlacementDriveSerializer,
    PlacementDriveUpdateSerializer,
    PlacementOfferSerializer,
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
        if student.status != StudentProfile.Status.ACTIVE:
            raise PermissionDenied(
                f"Only active students can apply to placement drives (current status: {student.status})."
            )
        if student.cgpa < drive.min_cgpa:
            return Response(
                {
                    "detail": (
                        f"Minimum CGPA {drive.min_cgpa} required for this drive; "
                        f"your verified CGPA is {student.cgpa}."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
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
        serializer = HumanDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            application = get_object_or_404(
                DriveApplication.objects.select_for_update(of=("self",)).select_related(
                    "drive", "student", "student__user"
                ),
                id=application_id,
            )
            self.check_object_permissions(request, application)
            if (
                data["human_decision"] == DriveApplication.HumanDecision.APPROVED
                and application.drive.status != PlacementDrive.Status.OPEN
            ):
                return Response(
                    {"detail": "Cannot approve applications for a closed placement drive."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            application.human_decision = data["human_decision"]
            application.decision_reason = data["decision_reason"]
            application.decided_by = request.user
            application.decided_at = timezone.now()
            application.save()

            if application.human_decision == DriveApplication.HumanDecision.APPROVED:
                from badges.engine import evaluate_badges_for_student

                evaluate_badges_for_student(
                    institution=membership.institution,
                    student=application.student,
                    actor=request.user,
                )

            dispatch_notification(
                institution=membership.institution,
                recipient=application.student.user,
                category=Notification.Category.SYSTEM,
                title=f"Placement Eligibility {application.human_decision.upper()}: {application.drive.company_name}",
                body=(
                    f"Officer decision for {application.drive.role_title}: "
                    f"{application.human_decision} ({application.decision_reason})."
                ),
                entity_type="DriveApplication",
                entity_id=str(application.id),
                idempotency_key=f"app-dec:{application.id}:{application.human_decision}",
            )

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


class InterviewRoundListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped interview rounds or schedules a round for an approved candidate."""

    permission_by_method = {
        "GET": "placement.interview.view",
        "POST": "placement.interview.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = InterviewRoundSerializer
    owner_field = "student__user"
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "application__human_decision": DriveApplication.HumanDecision.APPROVED,
    }

    @extend_schema(operation_id="v1_placements_interviews_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = InterviewRound.objects.select_related("application", "drive", "student", "student__user")
        scoped = self.scope_queryset(qs)
        if membership.role == MembershipRole.RECRUITER:
            scoped = scoped.filter(
                Q(drive__created_by=request.user) | Q(drive__is_recruiter_visible=True)
            )
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(operation_id="v1_placements_interviews_create")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        ser = InterviewScheduleSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        application = get_object_or_404(
            DriveApplication.objects.select_related("drive", "student", "student__user"),
            id=data["application_id"],
            institution_id=membership.institution_id,
        )
        if application.human_decision != DriveApplication.HumanDecision.APPROVED:
            return Response(
                {"detail": "Candidate must have human_decision=approved before scheduling interviews."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if membership.role == MembershipRole.RECRUITER:
            if application.drive.created_by_id != request.user.id:
                raise PermissionDenied("Recruiters can only schedule interviews for their own drives.")
            if not application.student.is_recruiter_visible:
                raise PermissionDenied("Student has withdrawn recruiter visibility consent.")

        now_iso = timezone.now().isoformat()
        interview = InterviewRound.objects.create(
            institution=membership.institution,
            application=application,
            drive=application.drive,
            student=application.student,
            round_number=data["round_number"],
            stage=data["stage"],
            scheduled_at=data["scheduled_at"],
            duration_minutes=data["duration_minutes"],
            location_or_link=data["location_or_link"],
            interviewer_name=data["interviewer_name"],
            interviewer_email=data["interviewer_email"],
            notes=data["notes"],
            created_by=request.user,
            history=[{"event": "scheduled", "by": request.user.email, "at": now_iso}],
        )
        dispatch_notification(
            institution=membership.institution,
            recipient=application.student.user,
            category=Notification.Category.INTERVIEW,
            title=f"Interview Scheduled: {application.drive.company_name} (Round {interview.round_number})",
            body=f"{interview.stage} interview with {interview.interviewer_name} scheduled at {interview.scheduled_at.isoformat()}.",
            entity_type="InterviewRound",
            entity_id=str(interview.id),
            idempotency_key=f"iv-sched:{interview.id}",
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="placement.interview_scheduled",
            entity_type="InterviewRound",
            entity_id=str(interview.id),
            summary=f"Scheduled Round {interview.round_number} ({interview.stage}) for {application.student.enrollment_number}",
        )
        return Response(self.serializer_class(interview).data, status=status.HTTP_201_CREATED)


class InterviewRoundDetailView(TenantScopedViewMixin, APIView):
    """Updates, reschedules, cancels, or submits technical evaluation for an interview round."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("placement.interview.manage")]
    serializer_class = InterviewRoundSerializer

    @extend_schema(operation_id="v1_placements_interviews_update")
    def patch(self, request, institution_id, interview_id):
        membership = self.get_verified_membership()
        ser = InterviewActionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        with transaction.atomic():
            interview = get_object_or_404(
                InterviewRound.objects.select_for_update(of=("self",)).select_related("drive", "student", "student__user"),
                id=interview_id,
                institution_id=membership.institution_id,
            )
            if membership.role == MembershipRole.RECRUITER:
                if interview.drive.created_by_id != request.user.id:
                    raise PermissionDenied("Recruiters can only update interviews for their own drives.")
                if not interview.student.is_recruiter_visible:
                    raise PermissionDenied("Student has withdrawn recruiter visibility consent.")

            if interview.status in {
                InterviewRound.Status.COMPLETED,
                InterviewRound.Status.CANCELLED,
            }:
                return Response(
                    {"detail": f"Interview round is terminal ({interview.status}) and cannot be modified."},
                    status=status.HTTP_409_CONFLICT,
                )

            event_label = data.get("status") or "updated"
            for field in (
                "status",
                "scheduled_at",
                "location_or_link",
                "notes",
                "technical_score",
                "recommendation",
                "feedback",
            ):
                if field in data:
                    setattr(interview, field, data[field])

            hist = list(interview.history or [])
            hist.append({"event": event_label, "by": request.user.email, "at": timezone.now().isoformat()})
            interview.history = hist
            interview.save()

            if event_label in {"rescheduled", "cancelled", "completed"}:
                dispatch_notification(
                    institution=membership.institution,
                    recipient=interview.student.user,
                    category=Notification.Category.INTERVIEW,
                    title=f"Interview {event_label.capitalize()}: {interview.drive.company_name}",
                    body=f"Round {interview.round_number} ({interview.stage}) status updated to {interview.status}.",
                    entity_type="InterviewRound",
                    entity_id=str(interview.id),
                    idempotency_key=f"iv-{event_label}:{interview.id}:{len(hist)}",
                )
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action=f"placement.interview_{event_label}",
                entity_type="InterviewRound",
                entity_id=str(interview.id),
                summary=f"Interview Round {interview.round_number} {event_label} ({interview.recommendation})",
            )
        return Response(self.serializer_class(interview).data)


class PlacementOfferListCreateView(TenantScopedViewMixin, APIView):
    """Lists confidential role-scoped offers or drafts a new placement offer."""

    permission_by_method = {
        "GET": "placement.offer.view",
        "POST": "placement.offer.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = PlacementOfferSerializer
    owner_field = "student__user"
    recruiter_filter = {"student__is_recruiter_visible": True}

    @extend_schema(operation_id="v1_placements_offers_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = PlacementOffer.objects.select_related("drive", "student", "student__user")
        scoped = self.scope_queryset(qs)
        if membership.role == MembershipRole.RECRUITER:
            scoped = scoped.filter(Q(offered_by=request.user) | Q(drive__created_by=request.user))
        elif membership.role == MembershipRole.STUDENT:
            scoped = scoped.filter(
                status__in=[
                    PlacementOffer.Status.RELEASED,
                    PlacementOffer.Status.ACCEPTED,
                    PlacementOffer.Status.REJECTED,
                    PlacementOffer.Status.WITHDRAWN,
                ]
            )
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(operation_id="v1_placements_offers_create")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        ser = OfferCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        with transaction.atomic():
            application = get_object_or_404(
                DriveApplication.objects.select_for_update(of=("self",)).select_related(
                    "drive", "student", "student__user"
                ),
                id=data["application_id"],
                institution_id=membership.institution_id,
            )
            if application.human_decision != DriveApplication.HumanDecision.APPROVED:
                return Response(
                    {"detail": "Offers can only be created for T&P-approved applications."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if membership.role == MembershipRole.RECRUITER:
                if application.drive.created_by_id != request.user.id:
                    raise PermissionDenied("Recruiters can only issue offers on their own drives.")
                if not application.student.is_recruiter_visible:
                    raise PermissionDenied("Student has withdrawn recruiter visibility consent.")
            if PlacementOffer.objects.filter(
                institution_id=membership.institution_id,
                application=application,
                status__in=[
                    PlacementOffer.Status.DRAFT,
                    PlacementOffer.Status.PENDING_APPROVAL,
                    PlacementOffer.Status.RELEASED,
                    PlacementOffer.Status.ACCEPTED,
                ],
            ).exists():
                return Response(
                    {"detail": "An active or accepted placement offer already exists for this application."},
                    status=status.HTTP_409_CONFLICT,
                )

            initial_status = (
                PlacementOffer.Status.PENDING_APPROVAL
                if membership.role == MembershipRole.RECRUITER
                else PlacementOffer.Status.RELEASED
            )
            now_iso = timezone.now().isoformat()
            offer = PlacementOffer.objects.create(
                institution=membership.institution,
                application=application,
                drive=application.drive,
                student=application.student,
                role_title=data["role_title"] or application.drive.role_title,
                compensation_lpa=data["compensation_lpa"],
                compensation_details=data["compensation_details"],
                joining_date=data.get("joining_date"),
                expires_at=data.get("expires_at"),
                status=initial_status,
                offered_by=request.user,
                approved_by=request.user if initial_status == PlacementOffer.Status.RELEASED else None,
                decision_notes=data["decision_notes"],
                status_history=[{"status": initial_status, "by": request.user.email, "at": now_iso}],
            )
            if initial_status == PlacementOffer.Status.RELEASED:
                dispatch_notification(
                    institution=membership.institution,
                    recipient=application.student.user,
                    category=Notification.Category.OFFER,
                    title=f"Placement Offer Released: {application.drive.company_name}",
                    body=f"Offer for {offer.role_title} ({offer.compensation_lpa}) has been released.",
                    entity_type="PlacementOffer",
                    entity_id=str(offer.id),
                    idempotency_key=f"offer-rel:{offer.id}",
                )
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="placement.offer_created",
                entity_type="PlacementOffer",
                entity_id=str(offer.id),
                summary=f"Created offer for {application.student.enrollment_number} ({offer.status})",
            )
        return Response(self.serializer_class(offer).data, status=status.HTTP_201_CREATED)


class PlacementOfferActionView(TenantScopedViewMixin, APIView):
    """Handles TPO offer approval/release, student acceptance/rejection, and offer withdrawal."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("placement.offer.view")]
    serializer_class = PlacementOfferSerializer

    @extend_schema(operation_id="v1_placements_offer_action")
    def post(self, request, institution_id, offer_id):
        membership = self.get_verified_membership()
        ser = OfferActionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        action = ser.validated_data["action"]
        notes = ser.validated_data["notes"]
        now = timezone.now()

        with transaction.atomic():
            offer = get_object_or_404(
                PlacementOffer.objects.select_for_update(of=("self",)).select_related(
                    "drive", "student", "student__user", "offered_by"
                ),
                id=offer_id,
                institution_id=membership.institution_id,
            )
            StudentProfile.objects.select_for_update().filter(id=offer.student_id).first()
            if membership.role == MembershipRole.RECRUITER and not offer.student.is_recruiter_visible:
                raise PermissionDenied("Student has withdrawn recruiter visibility consent.")

            if action in {"accept", "reject"}:
                if membership.role != MembershipRole.STUDENT or offer.student.user_id != request.user.id:
                    raise PermissionDenied("Only the recipient student can accept or reject an offer.")
                if offer.status != PlacementOffer.Status.RELEASED:
                    return Response(
                        {"detail": f"Only released offers can be accepted or declined (current: {offer.status})."},
                        status=status.HTTP_409_CONFLICT
                        if offer.status
                        in {
                            PlacementOffer.Status.ACCEPTED,
                            PlacementOffer.Status.REJECTED,
                            PlacementOffer.Status.WITHDRAWN,
                        }
                        else status.HTTP_400_BAD_REQUEST,
                    )
                if action == "accept" and PlacementOffer.objects.filter(
                    institution_id=membership.institution_id,
                    student_id=offer.student_id,
                    status=PlacementOffer.Status.ACCEPTED,
                ).exclude(id=offer.id).exists():
                    return Response(
                        {"detail": "Student has already accepted an active placement offer in this institution."},
                        status=status.HTTP_409_CONFLICT,
                    )
                if offer.expires_at and now > offer.expires_at:
                    offer.status = PlacementOffer.Status.WITHDRAWN
                    hist = list(offer.status_history or [])
                    hist.append({"status": "withdrawn", "by": "system:expired", "at": now.isoformat(), "notes": "Offer expired"})
                    offer.status_history = hist
                    offer.save()
                    return Response(
                        {"detail": "This placement offer has expired and can no longer be accepted."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                offer.status = (
                    PlacementOffer.Status.ACCEPTED
                    if action == "accept"
                    else PlacementOffer.Status.REJECTED
                )
                offer.responded_at = now
            elif action == "approve_and_release":
                if not role_has_permission(membership.role, "placement.application.review"):
                    raise PermissionDenied("Only authorized T&P Officers can approve and release offers.")
                if offer.status not in {
                    PlacementOffer.Status.DRAFT,
                    PlacementOffer.Status.PENDING_APPROVAL,
                }:
                    return Response(
                        {"detail": f"Offer cannot be released from state '{offer.status}'."},
                        status=status.HTTP_409_CONFLICT,
                    )
                offer.status = PlacementOffer.Status.RELEASED
                offer.approved_by = request.user
            elif action == "submit_for_approval":
                if not role_has_permission(membership.role, "placement.offer.manage"):
                    raise PermissionDenied("Permission required to submit offer for approval.")
                if offer.status != PlacementOffer.Status.DRAFT:
                    return Response(
                        {"detail": f"Only draft offers can be submitted for approval (current: {offer.status})."},
                        status=status.HTTP_409_CONFLICT,
                    )
                offer.status = PlacementOffer.Status.PENDING_APPROVAL
            elif action == "withdraw":
                if not role_has_permission(membership.role, "placement.offer.manage"):
                    raise PermissionDenied("Permission required to withdraw offer.")
                if membership.role == MembershipRole.RECRUITER and offer.offered_by_id != request.user.id:
                    raise PermissionDenied("Recruiters can only withdraw offers they created.")
                if offer.status in {
                    PlacementOffer.Status.REJECTED,
                    PlacementOffer.Status.WITHDRAWN,
                }:
                    return Response(
                        {"detail": f"Offer is already terminal ({offer.status}) and cannot be withdrawn."},
                        status=status.HTTP_409_CONFLICT,
                    )
                if offer.status == PlacementOffer.Status.ACCEPTED:
                    if membership.role != MembershipRole.TP_OFFICER or not notes.strip():
                        return Response(
                            {
                                "detail": (
                                    "Accepted offers can only be withdrawn for outcome correction by an "
                                    "authorized T&P Officer with a documented reason."
                                )
                            },
                            status=status.HTTP_409_CONFLICT,
                        )
                offer.status = PlacementOffer.Status.WITHDRAWN

            if notes:
                offer.decision_notes = notes
            hist = list(offer.status_history or [])
            hist.append({"status": offer.status, "by": request.user.email, "at": now.isoformat(), "notes": notes})
            offer.status_history = hist
            offer.save()

            if offer.status == PlacementOffer.Status.RELEASED:
                dispatch_notification(
                    institution=membership.institution,
                    recipient=offer.student.user,
                    category=Notification.Category.OFFER,
                    title=f"Placement Offer Released: {offer.drive.company_name}",
                    body=f"Offer for {offer.role_title} ({offer.compensation_lpa}) is ready for your response.",
                    entity_type="PlacementOffer",
                    entity_id=str(offer.id),
                    idempotency_key=f"offer-rel:{offer.id}",
                )
            elif offer.status in {PlacementOffer.Status.ACCEPTED, PlacementOffer.Status.REJECTED} and offer.offered_by:
                dispatch_notification(
                    institution=membership.institution,
                    recipient=offer.offered_by,
                    category=Notification.Category.OFFER,
                    title=f"Offer {offer.status.capitalize()}: {offer.student.enrollment_number}",
                    body=f"{offer.student.user.get_display_name()} {offer.status} offer for {offer.role_title}.",
                    entity_type="PlacementOffer",
                    entity_id=str(offer.id),
                    idempotency_key=f"offer-resp:{offer.id}:{offer.status}",
                )
            elif offer.status == PlacementOffer.Status.WITHDRAWN:
                dispatch_notification(
                    institution=membership.institution,
                    recipient=offer.student.user,
                    category=Notification.Category.OFFER,
                    title=f"Offer Withdrawn: {offer.drive.company_name}",
                    body=f"Offer for {offer.role_title} was withdrawn.",
                    entity_type="PlacementOffer",
                    entity_id=str(offer.id),
                    idempotency_key=f"offer-wdr:{offer.id}",
                )

            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action=f"placement.offer_{offer.status}",
                entity_type="PlacementOffer",
                entity_id=str(offer.id),
                summary=f"Offer {offer.role_title} for {offer.student.enrollment_number} transitioned to {offer.status}",
            )
        return Response(self.serializer_class(offer).data)


class PlacementReportsView(TenantScopedViewMixin, APIView):
    """Institutional placement, competency readiness, assessment, and outcome reporting."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("report.view")]

    @extend_schema(operation_id="v1_placements_reports")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        report_type = (request.query_params.get("type") or "summary").strip().lower()
        return Response(build_institution_reports(membership.institution_id, report_type))


class PlacementReportExportView(TenantScopedViewMixin, APIView):
    """Exports authorized institutional reports in genuine CSV or OpenXML XLSX formats."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("report.export")]

    @extend_schema(operation_id="v1_placements_reports_export")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        report_type = (request.query_params.get("type") or "summary").strip().lower()
        export_format = (request.query_params.get("export_format") or "csv").strip().lower()
        report = build_institution_reports(membership.institution_id, report_type)

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="report.exported",
            entity_type="Institution",
            entity_id=str(membership.institution_id),
            summary=f"Exported '{report_type}' institutional report as {export_format.upper()}",
        )
        if export_format == "xlsx":
            payload = build_xlsx_bytes(report_type, report["headers"], report["rows"])
            response = HttpResponse(
                payload,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            response["Content-Disposition"] = f'attachment; filename="talenttrace_{report_type}.xlsx"'
            return response

        payload = build_csv_bytes(report["headers"], report["rows"])
        response = HttpResponse(payload, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="talenttrace_{report_type}.csv"'
        return response
