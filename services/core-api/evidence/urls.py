from django.urls import path

from .views import (
    EvidenceAnalyzeView,
    EvidenceDetailView,
    EvidenceListCreateView,
    EvidenceVerifyView,
)

app_name = "evidence"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/evidence/",
        EvidenceListCreateView.as_view(),
        name="evidence-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/",
        EvidenceDetailView.as_view(),
        name="evidence-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/analyze/",
        EvidenceAnalyzeView.as_view(),
        name="evidence-analyze",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/verify/",
        EvidenceVerifyView.as_view(),
        name="evidence-verify",
    ),
]
