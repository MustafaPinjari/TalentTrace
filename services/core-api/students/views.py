from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from tenants.permissions import (
    HasPermissionCode,
    IsScopedRecruiterOrInstitutionStaff,
)
from tenants.scoping import TenantScopedViewMixin

from .models import StudentProfile
from .serializers import StudentProfileSerializer, StudentProfileUpdateSerializer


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
