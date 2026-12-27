from django.urls import path

from .views import (
    EvidenceAnalyzeView,
    EvidenceDetailView,
    EvidenceDownloadView,
    EvidenceListCreateView,
    EvidenceResubmitView,
    EvidenceRevisionListView,
    EvidenceScanView,
    EvidenceSignedUrlView,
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
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/resubmit/",
        EvidenceResubmitView.as_view(),
        name="evidence-resubmit",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/revisions/",
        EvidenceRevisionListView.as_view(),
        name="evidence-revisions",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/download/",
        EvidenceDownloadView.as_view(),
        name="evidence-download",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/signed-url/",
        EvidenceSignedUrlView.as_view(),
        name="evidence-signed-url",
    ),
    path(
        "institutions/<uuid:institution_id>/evidence/<uuid:evidence_id>/scan/",
        EvidenceScanView.as_view(),
        name="evidence-scan",
    ),
]
