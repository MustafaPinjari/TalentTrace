from django.urls import path

from .views import CompetencyListCreateView, SkillGapAnalysisView

app_name = "competencies"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/competencies/",
        CompetencyListCreateView.as_view(),
        name="competency-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/competencies/skill-gap/",
        SkillGapAnalysisView.as_view(),
        name="skill-gap",
    ),
]
