from django.contrib.auth import get_user_model
from rest_framework import serializers

from tenants.models import InstitutionMembership
from tenants.permission_codes import get_permissions_for_role

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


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


class UserProfileSerializer(serializers.ModelSerializer):
    memberships = serializers.SerializerMethodField()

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
        )
        read_only_fields = ("id", "email", "is_active", "date_joined", "memberships")

    def get_memberships(self, obj) -> list[dict]:
        active = obj.institution_memberships.active().select_related("institution")
        return MembershipSummarySerializer(active, many=True).data
