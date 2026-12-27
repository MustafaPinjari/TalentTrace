from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import Notification, NotificationPreference
from .serializers import NotificationPreferenceSerializer, NotificationSerializer


class NotificationListView(TenantScopedViewMixin, APIView):
    """Lists user-owned notifications inside the active institution."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("notification.view")]
    serializer_class = NotificationSerializer

    @extend_schema(
        operation_id="v1_notifications_list",
        responses=NotificationSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = Notification.objects.filter(
            institution_id=membership.institution_id,
            recipient=request.user,
        )[:100]
        return Response(self.serializer_class(qs, many=True).data)


class NotificationMarkReadView(TenantScopedViewMixin, APIView):
    """Marks a user-owned notification as read."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("notification.manage")]
    serializer_class = NotificationSerializer

    @extend_schema(
        operation_id="v1_notifications_mark_read",
        request=None,
        responses=NotificationSerializer,
    )
    def post(self, request, institution_id, notification_id):
        membership = self.get_verified_membership()
        notif = get_object_or_404(
            Notification,
            id=notification_id,
            institution_id=membership.institution_id,
            recipient=request.user,
        )
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = timezone.now()
            notif.save(update_fields=["is_read", "read_at"])
        return Response(self.serializer_class(notif).data)


class NotificationPreferenceView(TenantScopedViewMixin, APIView):
    """Retrieves or updates notification delivery preferences for the active user."""

    permission_by_method = {
        "GET": "notification.view",
        "PATCH": "notification.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = NotificationPreferenceSerializer

    @extend_schema(
        operation_id="v1_notifications_preferences_get",
        responses=NotificationPreferenceSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        prefs, _ = NotificationPreference.objects.get_or_create(
            institution=membership.institution,
            user=request.user,
        )
        return Response(self.serializer_class(prefs).data)

    @extend_schema(
        operation_id="v1_notifications_preferences_update",
        request=NotificationPreferenceSerializer,
        responses=NotificationPreferenceSerializer,
    )
    def patch(self, request, institution_id):
        membership = self.get_verified_membership()
        prefs, _ = NotificationPreference.objects.get_or_create(
            institution=membership.institution,
            user=request.user,
        )
        serializer = self.serializer_class(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
