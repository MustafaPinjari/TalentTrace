from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import DevicePushToken, Notification, NotificationPreference
from .push import get_push_provider_status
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


class DevicePushTokenView(TenantScopedViewMixin, APIView):
    """Registers, rotates, lists, or revokes FCM/APNs device tokens inside active tenant."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("notification.manage")]

    @extend_schema(operation_id="v1_notifications_devices_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        tokens = DevicePushToken.objects.filter(
            institution_id=membership.institution_id,
            user=request.user,
            is_active=True,
        )
        return Response(
            {
                "provider_status": get_push_provider_status(),
                "devices": [
                    {
                        "id": str(t.id),
                        "platform": t.platform,
                        "device_label": t.device_label,
                        "token_prefix": t.device_token[:12],
                        "last_seen_at": t.last_seen_at.isoformat(),
                    }
                    for t in tokens
                ],
            }
        )

    @extend_schema(operation_id="v1_notifications_devices_register")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        token = (request.data.get("device_token") or "").strip()
        platform = (request.data.get("platform") or DevicePushToken.Platform.ANDROID).strip().lower()
        label = (request.data.get("device_label") or "")[:120]
        if not token:
            return Response({"detail": "device_token is required."}, status=status.HTTP_400_BAD_REQUEST)
        obj, _ = DevicePushToken.objects.update_or_create(
            institution=membership.institution,
            user=request.user,
            device_token=token[:512],
            defaults={"platform": platform, "device_label": label, "is_active": True},
        )
        return Response(
            {
                "id": str(obj.id),
                "platform": obj.platform,
                "device_label": obj.device_label,
                "is_active": obj.is_active,
                "provider_status": get_push_provider_status(),
            },
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(operation_id="v1_notifications_devices_revoke")
    def delete(self, request, institution_id):
        membership = self.get_verified_membership()
        token_id = request.query_params.get("id")
        qs = DevicePushToken.objects.filter(
            institution_id=membership.institution_id,
            user=request.user,
        )
        if token_id:
            qs = qs.filter(id=token_id)
        updated = qs.update(is_active=False)
        return Response({"revoked_count": updated})
