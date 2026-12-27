from rest_framework import serializers

from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = (
            "id",
            "institution",
            "category",
            "title",
            "body",
            "entity_type",
            "entity_id",
            "is_read",
            "read_at",
            "email_status",
            "created_at",
        )
        read_only_fields = fields


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = (
            "id",
            "in_app_enabled",
            "email_enabled",
            "assessment_alerts",
            "verification_alerts",
            "interview_alerts",
            "offer_alerts",
            "updated_at",
        )
        read_only_fields = ("id", "updated_at")
