from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from audit.models import AuditEvent
from tenants.models import InstitutionMembership

from .models import User, UserManager
from .serializers import LoginSerializer, UserProfileSerializer


def _record_auth_audit(user, action: str, summary: str) -> None:
    """Logs auth security events per active institution without storing secrets/tokens."""
    if user is None:
        return
    memberships = (
        InstitutionMembership.objects.active()
        .select_related("institution")
        .filter(user=user)
    )
    seen_institutions = set()
    for m in memberships:
        if m.institution_id in seen_institutions:
            continue
        seen_institutions.add(m.institution_id)
        AuditEvent.record(
            institution=m.institution,
            actor=user,
            actor_type=AuditEvent.ActorType.USER,
            action=action,
            entity_type="User",
            entity_id=str(user.id),
            summary=summary,
        )


class DetailResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class CsrfCookieView(APIView):
    """Issues a CSRF cookie for browser SPA session authentication."""

    permission_classes = [AllowAny]
    serializer_class = DetailResponseSerializer

    @method_decorator(ensure_csrf_cookie)
    @extend_schema(responses={200: DetailResponseSerializer})
    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


class LoginRateThrottle(ScopedRateThrottle):
    """Brute-force throttle reading the active 'login' rate dynamically."""

    def get_rate(self):
        from django.conf import settings as dj_settings

        rates = dj_settings.REST_FRAMEWORK.get("DEFAULT_THROTTLE_RATES", {})
        return rates.get(self.scope, "15/min")


class EmailLoginView(APIView):
    """Email-and-password session authentication endpoint with brute-force throttling."""

    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]
    throttle_scope = "login"
    serializer_class = LoginSerializer

    @extend_schema(
        request=LoginSerializer,
        responses={200: UserProfileSerializer},
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = UserManager.normalize_email(serializer.validated_data["email"])
        password = serializer.validated_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is None or not user.is_active:
            target = User.objects.filter(email=email).first()
            _record_auth_audit(
                target,
                "account.login_failed",
                "Rejected invalid or inactive authentication attempt.",
            )
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
        _record_auth_audit(
            user,
            "account.login_succeeded",
            "Authenticated interactive session.",
        )
        return Response(
            UserProfileSerializer(user).data,
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DetailResponseSerializer

    @extend_schema(
        request=None,
        responses={200: DetailResponseSerializer},
    )
    def post(self, request):
        _record_auth_audit(
            request.user,
            "account.logout",
            "Terminated authenticated session.",
        )
        logout(request)
        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class CurrentUserProfileView(APIView):
    """Returns and updates the authenticated user's profile."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get(self, request):
        return Response(self.serializer_class(request.user).data)

    def patch(self, request):
        serializer = self.serializer_class(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
