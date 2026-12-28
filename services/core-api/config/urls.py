"""URL configuration for TalentTrace Core API."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


from assessments.views import AssessmentRunnerCallbackView
from badges.views import GlobalBadgeVerificationPublicView
from billing.views import StripeWebhookView
from ops.views import ReadinessCheckView
from students.views import (
    MyStudentDigitalIdVerificationView,
    MyStudentDigitalIdView,
    PublicStudentVerifyPhotoView,
    PublicStudentVerifyView,
)


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    service = serializers.CharField()


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    serializer_class = HealthResponseSerializer

    def get(self, request):
        return Response({"status": "ok", "service": "core-api"})


urlpatterns = [
    *( [path("admin/", admin.site.urls)] if getattr(settings, "DJANGO_ENABLE_ADMIN", False) else [] ),
    path("api/v1/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/health/ready/", ReadinessCheckView.as_view(), name="readiness-check"),
    path(
        "api/v1/badges/verify/<uuid:verification_code>/",
        GlobalBadgeVerificationPublicView.as_view(),
        name="badge-verify-global",
    ),
    path(
        "api/v1/student/digital-id/",
        MyStudentDigitalIdView.as_view(),
        name="student-digital-id-top",
    ),
    path(
        "api/v1/student/digital-id/verification/",
        MyStudentDigitalIdVerificationView.as_view(),
        name="student-digital-id-verification-top",
    ),
    path(
        "api/v1/public/verify/student/<str:token>/",
        PublicStudentVerifyView.as_view(),
        name="public-student-verify",
    ),
    path(
        "api/v1/public/verify/student/<str:token>/photo/",
        PublicStudentVerifyPhotoView.as_view(),
        name="public-student-verify-photo",
    ),
    path(
        "api/v1/billing/webhooks/stripe/",
        StripeWebhookView.as_view(),
        name="billing-stripe-webhook",
    ),
    path("api/v1/assessments/runner-callback/", AssessmentRunnerCallbackView.as_view(), name="runner-callback"),
    path("api/v1/accounts/", include("accounts.urls")),
    path("api/v1/tenants/", include("tenants.urls")),
    path("api/v1/tenants/", include("students.urls")),
    path("api/v1/tenants/", include("evidence.urls")),
    path("api/v1/tenants/", include("competencies.urls")),
    path("api/v1/tenants/", include("assessments.urls")),
    path("api/v1/tenants/", include("placements.urls")),
    path("api/v1/tenants/", include("audit.urls")),
    path("api/v1/tenants/", include("ops.urls")),
    path("api/v1/tenants/", include("integrations.urls")),
    path("api/v1/tenants/", include("notifications.urls")),
    path("api/v1/tenants/", include("badges.urls")),
    path("api/v1/tenants/", include("billing.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
