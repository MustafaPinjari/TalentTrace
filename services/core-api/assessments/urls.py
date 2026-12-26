from django.urls import path

from .views import (
    AssessmentAttemptListCreateView,
    AssessmentAttemptReviewView,
    PracticalAssessmentListCreateView,
)

app_name = "assessments"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/assessments/",
        PracticalAssessmentListCreateView.as_view(),
        name="assessment-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/attempts/",
        AssessmentAttemptListCreateView.as_view(),
        name="attempt-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/attempts/<uuid:attempt_id>/review/",
        AssessmentAttemptReviewView.as_view(),
        name="attempt-review",
    ),
]
