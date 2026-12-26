from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Institution, InstitutionMembership, MembershipRole, MembershipStatus

User = get_user_model()


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = (
            "id",
            "name",
            "slug",
            "code",
            "domain",
            "is_active",
            "created_at",
        )
        read_only_fields = fields


class InstitutionMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_full_name = serializers.CharField(source="user.full_name", read_only=True)
    institution_id = serializers.UUIDField(source="institution.id", read_only=True)

    class Meta:
        model = InstitutionMembership
        fields = (
            "id",
            "institution_id",
            "user",
            "user_email",
            "user_full_name",
            "role",
            "status",
            "is_active",
            "is_recruiter_visible",
            "joined_at",
            "created_at",
        )
        read_only_fields = ("id", "institution_id", "joined_at", "created_at")


class MembershipAssignSerializer(serializers.Serializer):
    """Assigns or updates a user's membership strictly within the verified institution."""

    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=MembershipRole.choices)
    status = serializers.ChoiceField(
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
    )
    is_active = serializers.BooleanField(default=True)
    is_recruiter_visible = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if attrs["status"] != MembershipStatus.ACTIVE and attrs["is_active"]:
            raise serializers.ValidationError(
                "is_active must be False when membership status is not active."
            )
        if not User.objects.filter(id=attrs["user_id"]).exists():
            raise serializers.ValidationError({"user_id": "User does not exist."})
        return attrs


class MembershipUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstitutionMembership
        fields = ("role", "status", "is_active", "is_recruiter_visible")

    def validate(self, attrs):
        next_status = attrs.get("status", self.instance.status)
        next_active = attrs.get("is_active", self.instance.is_active)
        if next_status != MembershipStatus.ACTIVE and next_active:
            raise serializers.ValidationError(
                "is_active must be False when membership status is not active."
            )
        return attrs
