from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from tenants.models import MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.permissions import (
    HasPermissionCode,
    IsScopedRecruiterOrInstitutionStaff,
)
from tenants.scoping import TenantScopedViewMixin

from .models import EducationRecord, StudentProfile
from .serializers import (
    EducationRecordCreateSerializer,
    EducationRecordSerializer,
    StudentProfileSerializer,
    StudentProfileUpdateSerializer,
)


class StudentProfileListView(TenantScopedViewMixin, APIView):
    """Lists student profiles according to verified institution role."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("student.profile.view")]
    serializer_class = StudentProfileSerializer
    recruiter_filter = {"is_recruiter_visible": True}

    @extend_schema(
        operation_id="v1_students_list",
        responses=StudentProfileSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = StudentProfile.objects.select_related("user", "institution")
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)


class MyStudentProfileView(TenantScopedViewMixin, APIView):
    """Allows an authenticated student to inspect or update their consent & dossier profile."""

    permission_by_method = {
        "GET": "student.profile.view",
        "PATCH": "student.profile.update",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = StudentProfileSerializer

    @extend_schema(
        operation_id="v1_students_me_retrieve",
        responses=StudentProfileSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution"),
            institution_id=membership.institution_id,
            user=request.user,
        )
        return Response(self.serializer_class(profile).data)

    @extend_schema(
        operation_id="v1_students_me_update",
        request=StudentProfileUpdateSerializer,
        responses=StudentProfileSerializer,
    )
    def patch(self, request, institution_id):
        membership = self.get_verified_membership()
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution"),
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = StudentProfileUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.profile_updated",
            entity_type="StudentProfile",
            entity_id=str(profile.id),
            summary=f"Updated student profile & recruiter consent ({profile.is_recruiter_visible})",
            payload={"is_recruiter_visible": profile.is_recruiter_visible},
        )
        return Response(self.serializer_class(profile).data)


class StudentProfileDetailView(TenantScopedViewMixin, APIView):
    """Allows staff or scoped recruiters to inspect an individual consented student profile."""

    permission_classes = [IsAuthenticated, IsScopedRecruiterOrInstitutionStaff]
    serializer_class = StudentProfileSerializer

    @extend_schema(
        operation_id="v1_students_retrieve",
        responses=StudentProfileSerializer,
    )
    def get(self, request, institution_id, student_id):
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution"),
            id=student_id,
        )
        self.check_object_permissions(request, profile)
        return Response(self.serializer_class(profile).data)


class EducationRecordListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped education history or creates an education record."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("student.profile.view")]
    serializer_class = EducationRecordSerializer
    recruiter_filter = {"student__is_recruiter_visible": True}

    @extend_schema(
        operation_id="v1_students_education_list",
        responses=EducationRecordSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = EducationRecord.objects.select_related("student", "student__user", "institution")
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_students_education_create",
        request=EducationRecordCreateSerializer,
        responses={201: EducationRecordSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = EducationRecordCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        requested_student_id = data.pop("student_id", None)

        if membership.role == MembershipRole.STUDENT:
            student = get_object_or_404(
                StudentProfile,
                institution_id=membership.institution_id,
                user=request.user,
            )
            if requested_student_id and requested_student_id != student.id:
                raise PermissionDenied("Students cannot add education records to peer profiles.")
            verified_flag = False
        elif role_has_permission(membership.role, "student.profile.view_all") and membership.role == MembershipRole.TP_OFFICER:
            if not requested_student_id:
                return Response(
                    {"detail": "student_id is required when adding verified institutional records."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            student = get_object_or_404(
                StudentProfile,
                id=requested_student_id,
                institution_id=membership.institution_id,
            )
            verified_flag = True
        else:
            raise PermissionDenied("You do not have permission to create education records.")

        record = EducationRecord.objects.create(
            institution=membership.institution,
            user=student.user,
            student=student,
            is_verified_by_institution=verified_flag,
            **data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.education_added",
            entity_type="EducationRecord",
            entity_id=str(record.id),
            summary=f"Added education record ({record.degree}) verified={verified_flag}",
        )
        return Response(
            self.serializer_class(record).data,
            status=status.HTTP_201_CREATED,
        )
