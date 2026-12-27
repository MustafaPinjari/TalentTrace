from django.urls import path

from .sso_views import (
    SSOAuthorizeView,
    SSOCallbackView,
    SSOLogoutView,
    SSOProviderListCreateView,
    TenantEventStreamView,
)
from .views import (
    InstitutionDashboardView,
    InstitutionDetailView,
    InstitutionInvitationListCreateView,
    InstitutionMembershipDetailView,
    InstitutionMembershipListCreateView,
    InstitutionRbacMatrixView,
    MyInstitutionsListView,
    RecruiterScopedDirectoryDetailView,
    RecruiterScopedDirectoryView,
)

app_name = "tenants"

urlpatterns = [
    path("institutions/", MyInstitutionsListView.as_view(), name="institution-list"),
    path(
        "institutions/<uuid:institution_id>/",
        InstitutionDetailView.as_view(),
        name="institution-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/dashboard/",
        InstitutionDashboardView.as_view(),
        name="institution-dashboard",
    ),
    path(
        "institutions/<uuid:institution_id>/rbac/",
        InstitutionRbacMatrixView.as_view(),
        name="institution-rbac",
    ),
    path(
        "institutions/<uuid:institution_id>/memberships/",
        InstitutionMembershipListCreateView.as_view(),
        name="membership-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/memberships/<uuid:membership_id>/",
        InstitutionMembershipDetailView.as_view(),
        name="membership-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/invitations/",
        InstitutionInvitationListCreateView.as_view(),
        name="invitation-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/directory/",
        RecruiterScopedDirectoryView.as_view(),
        name="recruiter-directory",
    ),
    path(
        "institutions/<uuid:institution_id>/directory/<uuid:membership_id>/",
        RecruiterScopedDirectoryDetailView.as_view(),
        name="recruiter-directory-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/sso/providers/",
        SSOProviderListCreateView.as_view(),
        name="sso-provider-list",
    ),
    path(
        "institutions/<uuid:institution_id>/sso/authorize/",
        SSOAuthorizeView.as_view(),
        name="sso-authorize",
    ),
    path(
        "institutions/<uuid:institution_id>/sso/callback/",
        SSOCallbackView.as_view(),
        name="sso-callback",
    ),
    path(
        "institutions/<uuid:institution_id>/sso/logout/",
        SSOLogoutView.as_view(),
        name="sso-logout",
    ),
    path(
        "institutions/<uuid:institution_id>/events/stream/",
        TenantEventStreamView.as_view(),
        name="events-stream",
    ),
]
