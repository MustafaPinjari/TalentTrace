from django.urls import path

from .views import (
    CompetencyAppealView,
    CompetencyHistoryListView,
    CompetencyListCreateView,
    CompetencyReviewView,
    CompetencyTaxonomyListCreateView,
    SkillGapAnalysisView,
)

app_name = "competencies"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/competencies/",
        CompetencyListCreateView.as_view(),
        name="competency-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/<uuid:competency_id>/appeal/",
        CompetencyAppealView.as_view(),
        name="competency-appeal",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/<uuid:competency_id>/review/",
        CompetencyReviewView.as_view(),
        name="competency-review",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/taxonomy/",
        CompetencyTaxonomyListCreateView.as_view(),
        name="competency-taxonomy",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/history/",
        CompetencyHistoryListView.as_view(),
        name="competency-history",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/skill-gap/",
        SkillGapAnalysisView.as_view(),
        name="skill-gap",
    ),
]
