from django.urls import path

from .views import (
    DriveApplicationsListView,
    DriveApplyView,
    DriveAdvisoryShortlistView,
    HumanPlacementDecisionView,
    JobAnalysisView,
    PlacementDriveDetailView,
    PlacementDriveListCreateView,
)

app_name = "placements"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/placements/analyze-jd/",
        JobAnalysisView.as_view(),
        name="analyze-jd",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/drives/",
        PlacementDriveListCreateView.as_view(),
        name="drive-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/drives/<uuid:drive_id>/",
        PlacementDriveDetailView.as_view(),
        name="drive-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/drives/<uuid:drive_id>/apply/",
        DriveApplyView.as_view(),
        name="drive-apply",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/drives/<uuid:drive_id>/shortlist/",
        DriveAdvisoryShortlistView.as_view(),
        name="drive-shortlist",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/applications/",
        DriveApplicationsListView.as_view(),
        name="application-list",
    ),
    path(
        "institutions/<uuid:institution_id>/placements/applications/<uuid:application_id>/decision/",
        HumanPlacementDecisionView.as_view(),
        name="human-decision",
    ),
]
