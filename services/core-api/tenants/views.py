from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent

from .dashboard import build_rbac_matrix_payload, build_role_dashboard_payload
from .models import Institution, InstitutionMembership
from .permissions import (
    HasPermissionCode,
    IsActiveTenantMember,
    IsScopedRecruiterOrInstitutionStaff,
    IsStudentSelfOrInstitutionStaff,
)
from .rls import set_db_user_context
from .scoping import TenantScopedViewMixin, resolve_verified_membership
from .serializers import (
    InstitutionMembershipSerializer,
    InstitutionSerializer,
    MembershipAssignSerializer,
    MembershipUpdateSerializer,
)


def _reject_mismatched_client_tenant(request, verified_institution_id) -> None:
    """Rejects requests whose payload tries to target a different tenant/institution."""
    if not isinstance(request.data, dict):
        return
    for key in ("institution", "institution_id", "tenant_id"):
        if key in request.data and str(request.data[key]) != str(verified_institution_id):
            raise PermissionDenied("Client-supplied tenant identifier is not permitted.")


class MyInstitutionsListView(APIView):
    """Lists only institutions where the authenticated user holds an active membership."""

    permission_classes = [IsAuthenticated]
    serializer_class = InstitutionSerializer

    @extend_schema(
        operation_id="v1_tenants_institutions_list",
        responses=InstitutionSerializer(many=True),
    )
    def get(self, request):
        set_db_user_context(user_id=request.user.id, user_email=request.user.email)
        institutions = Institution.objects.filter(
            memberships__user=request.user,
            memberships__is_active=True,
            memberships__status="active",
            is_active=True,
        ).distinct()
        return Response(self.serializer_class(institutions, many=True).data)


class InstitutionDetailView(TenantScopedViewMixin, APIView):
    """Returns details for a single verified institution."""

    permission_classes = [IsAuthenticated, IsActiveTenantMember]
    serializer_class = InstitutionSerializer

    @extend_schema(
        operation_id="v1_tenants_institutions_retrieve",
        responses=InstitutionSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        self.check_object_permissions(request, membership.institution)
        return Response(self.serializer_class(membership.institution).data)


class InstitutionMembershipListCreateView(TenantScopedViewMixin, APIView):
    """Lists tenant-scoped memberships or assigns a membership (University Admin only)."""

    serializer_class = InstitutionMembershipSerializer
    permission_by_method = {
        "GET": "institution.membership.view",
        "POST": "institution.membership.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]

    @extend_schema(
        operation_id="v1_tenants_memberships_list",
        responses=InstitutionMembershipSerializer(many=True),
    )
    def get(self, request, institution_id):
        queryset = InstitutionMembership.objects.select_related("institution", "user")
        scoped = self.scope_queryset(queryset)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_tenants_memberships_create",
        request=MembershipAssignSerializer,
        responses={200: InstitutionMembershipSerializer, 201: InstitutionMembershipSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)

        serializer = MembershipAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        created_or_updated, created = InstitutionMembership.objects.update_or_create(
            institution=membership.institution,
            user_id=data["user_id"],
            defaults={
                "role": data["role"],
                "status": data["status"],
                "is_active": data["is_active"],
                "is_recruiter_visible": data["is_recruiter_visible"],
                "invited_by": request.user,
            },
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="membership.assigned" if created else "membership.updated",
            entity_type="InstitutionMembership",
            entity_id=str(created_or_updated.id),
            summary=f"Set role {created_or_updated.role} ({created_or_updated.status}) for {created_or_updated.user.email}",
            payload={
                "role": created_or_updated.role,
                "status": created_or_updated.status,
                "is_active": created_or_updated.is_active,
            },
        )
        return Response(
            self.serializer_class(created_or_updated).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class InstitutionMembershipDetailView(TenantScopedViewMixin, APIView):
    """Reads (student self or staff) or updates (University Admin) a membership."""

    serializer_class = InstitutionMembershipSerializer

    def get_permissions(self):
        if self.request.method in ("PATCH", "PUT"):
            return [
                IsAuthenticated(),
                HasPermissionCode.for_code("institution.membership.manage")(),
            ]
        return [
            IsAuthenticated(),
            HasPermissionCode.for_code("institution.membership.view")(),
            IsStudentSelfOrInstitutionStaff(),
        ]

    def _get_target_membership(self, request, membership_id):
        target = get_object_or_404(
            InstitutionMembership.objects.select_related("institution", "user"),
            id=membership_id,
        )
        self.check_object_permissions(request, target)
        return target

    @extend_schema(
        operation_id="v1_tenants_memberships_retrieve",
        responses=InstitutionMembershipSerializer,
    )
    def get(self, request, institution_id, membership_id):
        target = self._get_target_membership(request, membership_id)
        return Response(self.serializer_class(target).data)

    @extend_schema(
        operation_id="v1_tenants_memberships_partial_update",
        request=MembershipUpdateSerializer,
        responses=InstitutionMembershipSerializer,
    )
    def patch(self, request, institution_id, membership_id):
        verified = resolve_verified_membership(request, view=self)
        _reject_mismatched_client_tenant(request, verified.institution_id)
        target = self._get_target_membership(request, membership_id)

        serializer = MembershipUpdateSerializer(
            target, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        AuditEvent.record(
            institution=verified.institution,
            actor=request.user,
            action="membership.updated",
            entity_type="InstitutionMembership",
            entity_id=str(target.id),
            summary=f"Updated {target.user.email} -> role={target.role}, status={target.status}, active={target.is_active}",
            payload={
                "role": target.role,
                "status": target.status,
                "is_active": target.is_active,
            },
        )
        return Response(self.serializer_class(target).data)


class RecruiterScopedDirectoryView(TenantScopedViewMixin, APIView):
    """Demonstrates explicitly scoped recruiter access vs institutional staff visibility."""

    permission_classes = [IsAuthenticated, IsScopedRecruiterOrInstitutionStaff]
    serializer_class = InstitutionMembershipSerializer

    @extend_schema(
        operation_id="v1_tenants_directory_list",
        responses=InstitutionMembershipSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        base = InstitutionMembership.objects.active().select_related(
            "institution", "user"
        ).filter(institution_id=membership.institution_id)

        if membership.role == "recruiter":
            base = base.filter(
                Q(user=request.user) | Q(is_recruiter_visible=True)
            )
        return Response(self.serializer_class(base, many=True).data)


class RecruiterScopedDirectoryDetailView(TenantScopedViewMixin, APIView):
    """Object-level check for explicitly recruiter-visible records."""

    permission_classes = [IsAuthenticated, IsScopedRecruiterOrInstitutionStaff]
    serializer_class = InstitutionMembershipSerializer

    @extend_schema(
        operation_id="v1_tenants_directory_retrieve",
        responses=InstitutionMembershipSerializer,
    )
    def get(self, request, institution_id, membership_id):
        target = get_object_or_404(
            InstitutionMembership.objects.select_related("institution", "user"),
            id=membership_id,
        )
        self.check_object_permissions(request, target)
        return Response(self.serializer_class(target).data)


class DashboardOverviewResponseSerializer(serializers.Serializer):
    institution = serializers.DictField()
    membership = serializers.DictField()
    metrics = serializers.DictField()
    module_statuses = serializers.ListField(child=serializers.DictField())


class RbacMatrixResponseSerializer(serializers.Serializer):
    institution_id = serializers.CharField()
    active_role = serializers.CharField()
    granted_permissions = serializers.ListField(child=serializers.CharField())
    full_matrix_available = serializers.BooleanField()
    roles = serializers.DictField()
    catalog = serializers.ListField(child=serializers.DictField())


class InstitutionDashboardView(TenantScopedViewMixin, APIView):
    """Returns role-scoped real database dashboard metrics and module status."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("dashboard.view")]
    serializer_class = DashboardOverviewResponseSerializer

    @extend_schema(
        operation_id="v1_tenants_dashboard_retrieve",
        responses=DashboardOverviewResponseSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        return Response(build_role_dashboard_payload(membership))


class InstitutionRbacMatrixView(TenantScopedViewMixin, APIView):
    """Returns effective permission codes and full policy matrix for governance inspection."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("dashboard.view")]
    serializer_class = RbacMatrixResponseSerializer

    @extend_schema(
        operation_id="v1_tenants_rbac_retrieve",
        responses=RbacMatrixResponseSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        return Response(build_rbac_matrix_payload(membership))
