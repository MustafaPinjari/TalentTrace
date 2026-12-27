from django.urls import path

from .views import (
    DevicePushTokenView,
    NotificationListView,
    NotificationMarkReadView,
    NotificationPreferenceView,
)

app_name = "notifications"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/notifications/",
        NotificationListView.as_view(),
        name="notification-list",
    ),
    path(
        "institutions/<uuid:institution_id>/notifications/<uuid:notification_id>/read/",
        NotificationMarkReadView.as_view(),
        name="notification-mark-read",
    ),
    path(
        "institutions/<uuid:institution_id>/notifications/preferences/",
        NotificationPreferenceView.as_view(),
        name="notification-preferences",
    ),
    path(
        "institutions/<uuid:institution_id>/notifications/devices/",
        DevicePushTokenView.as_view(),
        name="notification-devices",
    ),
]
