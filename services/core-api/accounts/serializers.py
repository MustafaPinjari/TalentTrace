from django.contrib.auth import get_user_model
from rest_framework import serializers

from tenants.models import InstitutionMembership
from tenants.permission_codes import get_permissions_for_role

from .models import MFADevice, UserSession

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    otp_code = serializers.CharField(required=False, allow_blank=True, default="")
    recovery_code = serializers.CharField(required=False, allow_blank=True, default="")


class MembershipSummarySerializer(serializers.ModelSerializer):
    institution_id = serializers.UUIDField(source="institution.id", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    institution_code = serializers.CharField(source="institution.code", read_only=True)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = InstitutionMembership
        fields = (
            "id",
            "institution_id",
            "institution_name",
            "institution_code",
            "role",
            "status",
            "is_active",
            "permissions",
        )

    def get_permissions(self, obj) -> list[str]:
        return list(get_permissions_for_role(obj.role))


class MFADeviceSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = MFADevice
        fields = ("id", "device_type", "label", "is_verified", "last_used_at", "created_at")
        read_only_fields = fields


class UserSessionSerializer(serializers.ModelSerializer):
    is_current = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = (
            "id",
            "session_key_prefix",
            "user_agent",
            "ip_prefix",
            "is_revoked",
            "revoked_at",
            "last_seen_at",
            "expires_at",
            "created_at",
            "is_current",
        )
        read_only_fields = fields

    def get_is_current(self, obj) -> bool:
        current_hash = self.context.get("current_session_hash", "")
        return bool(current_hash and obj.session_key_hash == current_hash)


class UserProfileSerializer(serializers.ModelSerializer):
    memberships = serializers.SerializerMethodField()
    mfa_enabled = serializers.SerializerMethodField()
    mfa_devices = serializers.SerializerMethodField()
    active_session_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone_number",
            "headline",
            "is_active",
            "date_joined",
            "memberships",
            "mfa_enabled",
            "mfa_devices",
            "active_session_count",
        )
        read_only_fields = (
            "id",
            "email",
            "is_active",
            "date_joined",
            "memberships",
            "mfa_enabled",
            "mfa_devices",
            "active_session_count",
        )

    def get_memberships(self, obj) -> list[dict]:
        active = obj.institution_memberships.active().select_related("institution")
        return MembershipSummarySerializer(active, many=True).data

    def get_mfa_enabled(self, obj) -> bool:
        return obj.mfa_devices.filter(is_verified=True).exists()

    def get_mfa_devices(self, obj) -> list[dict]:
        return MFADeviceSummarySerializer(obj.mfa_devices.filter(is_verified=True), many=True).data

    def get_active_session_count(self, obj) -> int:
        return obj.tracked_sessions.filter(is_revoked=False).count()
