from django.urls import path

from .views import (
    CompetencyHistoryListView,
    CompetencyListCreateView,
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
