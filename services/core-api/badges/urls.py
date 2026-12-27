from django.urls import path

from .views import (
    BadgeAwardRevokeView,
    BadgeDefinitionDetailView,
    BadgeDefinitionListView,
    BadgeEvaluateView,
    BadgeVerificationPublicView,
    StudentBadgeCollectionView,
)

app_name = "badges"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/badges/definitions/",
        BadgeDefinitionListView.as_view(),
        name="definition-list",
    ),
    path(
        "institutions/<uuid:institution_id>/badges/definitions/<uuid:definition_id>/",
        BadgeDefinitionDetailView.as_view(),
        name="definition-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/badges/",
        StudentBadgeCollectionView.as_view(),
        name="collection",
    ),
    path(
        "institutions/<uuid:institution_id>/badges/evaluate/",
        BadgeEvaluateView.as_view(),
        name="evaluate",
    ),
    path(
        "institutions/<uuid:institution_id>/badges/awards/<uuid:award_id>/revoke/",
        BadgeAwardRevokeView.as_view(),
        name="award-revoke",
    ),
    path(
        "institutions/<uuid:institution_id>/badges/verify/<uuid:verification_code>/",
        BadgeVerificationPublicView.as_view(),
        name="verify-code",
    ),
]
