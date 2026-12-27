from django.urls import path

from .views import (
    GitHubAuthorizeView,
    GitHubCallbackView,
    GitHubDisconnectView,
    GitHubLinkRepoView,
    GitHubRepositoriesView,
    GitHubStatusView,
    GitHubSyncRepoView,
    SISConnectorStatusView,
    SISReconcileView,
)

app_name = "integrations"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/integrations/github/status/",
        GitHubStatusView.as_view(),
        name="github-status",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/authorize/",
        GitHubAuthorizeView.as_view(),
        name="github-authorize",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/callback/",
        GitHubCallbackView.as_view(),
        name="github-callback",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/disconnect/",
        GitHubDisconnectView.as_view(),
        name="github-disconnect",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/repos/",
        GitHubRepositoriesView.as_view(),
        name="github-repos",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/repos/link/",
        GitHubLinkRepoView.as_view(),
        name="github-repo-link",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/github/repos/<uuid:repo_id>/sync/",
        GitHubSyncRepoView.as_view(),
        name="github-repo-sync",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/sis/",
        SISConnectorStatusView.as_view(),
        name="sis-status",
    ),
    path(
        "institutions/<uuid:institution_id>/integrations/sis/reconcile/",
        SISReconcileView.as_view(),
        name="sis-reconcile",
    ),
]
