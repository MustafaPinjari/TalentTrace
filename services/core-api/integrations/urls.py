from django.urls import path

from .views import (
    GitHubAuthorizeView,
    GitHubCallbackView,
    GitHubDisconnectView,
    GitHubLinkRepoView,
    GitHubRepositoriesView,
    GitHubStatusView,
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
]
