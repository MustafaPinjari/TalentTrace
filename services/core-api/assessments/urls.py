from django.urls import path

from .views import (
    AssessmentAssignmentListCreateView,
    AssessmentAttemptDefenseView,
    AssessmentAttemptIntegrityView,
    AssessmentAttemptListCreateView,
    AssessmentAttemptReviewView,
    AssessmentAttemptSubmitView,
    AssessmentStartView,
    PracticalAssessmentListCreateView,
    QuestionBankDetailView,
    QuestionBankGenerateView,
    QuestionBankListCreateView,
)

app_name = "assessments"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/assessments/question-bank/",
        QuestionBankListCreateView.as_view(),
        name="question-bank-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/question-bank/generate/",
        QuestionBankGenerateView.as_view(),
        name="question-bank-generate",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/question-bank/<uuid:item_id>/",
        QuestionBankDetailView.as_view(),
        name="question-bank-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/assignments/",
        AssessmentAssignmentListCreateView.as_view(),
        name="assignment-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/assignments/<uuid:assignment_id>/start/",
        AssessmentStartView.as_view(),
        name="assignment-start",
    ),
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
        "institutions/<uuid:institution_id>/assessments/attempts/<uuid:attempt_id>/submit/",
        AssessmentAttemptSubmitView.as_view(),
        name="attempt-submit-existing",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/attempts/<uuid:attempt_id>/defense/",
        AssessmentAttemptDefenseView.as_view(),
        name="attempt-defense",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/attempts/<uuid:attempt_id>/integrity/",
        AssessmentAttemptIntegrityView.as_view(),
        name="attempt-integrity",
    ),
    path(
        "institutions/<uuid:institution_id>/assessments/attempts/<uuid:attempt_id>/review/",
        AssessmentAttemptReviewView.as_view(),
        name="attempt-review",
    ),
]
