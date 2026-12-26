from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserManager
from .serializers import LoginSerializer, UserProfileSerializer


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


class EmailLoginView(APIView):
    """Email-and-password session authentication endpoint."""

    permission_classes = [AllowAny]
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
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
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
