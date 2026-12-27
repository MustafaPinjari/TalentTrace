from rest_framework import serializers

from .models import BadgeDefinition, StudentBadgeAward


class BadgeDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BadgeDefinition
        fields = (
            "id",
            "slug",
            "name",
            "description",
            "category",
            "badge_group",
            "image_path",
            "mobile_asset",
            "source_filename",
            "unlock_criteria",
            "rarity",
            "verification_requirement",
            "target_skill",
            "rule_type",
            "threshold",
            "is_core_22",
            "is_active",
            "sort_order",
        )
        read_only_fields = (
            "id",
            "slug",
            "badge_group",
            "image_path",
            "mobile_asset",
            "source_filename",
            "rule_type",
            "is_core_22",
            "sort_order",
        )


class StudentBadgeAwardSerializer(serializers.ModelSerializer):
    badge_slug = serializers.CharField(source="badge.slug", read_only=True)
    badge_name = serializers.CharField(source="badge.name", read_only=True)
    description = serializers.CharField(source="badge.description", read_only=True)
    category = serializers.CharField(source="badge.category", read_only=True)
    badge_group = serializers.CharField(source="badge.badge_group", read_only=True)
    image_path = serializers.CharField(source="badge.image_path", read_only=True)
    mobile_asset = serializers.CharField(source="badge.mobile_asset", read_only=True)
    rarity = serializers.CharField(source="badge.rarity", read_only=True)
    unlock_criteria = serializers.CharField(source="badge.unlock_criteria", read_only=True)
    verification_requirement = serializers.CharField(source="badge.verification_requirement", read_only=True)
    target_skill = serializers.CharField(source="badge.target_skill", read_only=True)
    is_core_22 = serializers.BooleanField(source="badge.is_core_22", read_only=True)
    student_id = serializers.UUIDField(source="student.id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    enrollment_number = serializers.CharField(source="student.enrollment_number", read_only=True)

    class Meta:
        model = StudentBadgeAward
        fields = (
            "id",
            "badge",
            "badge_slug",
            "badge_name",
            "description",
            "category",
            "badge_group",
            "image_path",
            "mobile_asset",
            "rarity",
            "unlock_criteria",
            "verification_requirement",
            "target_skill",
            "is_core_22",
            "student_id",
            "student_name",
            "enrollment_number",
            "status",
            "competency",
            "assessment_attempt",
            "evidence",
            "verification_code",
            "award_reason",
            "earned_at",
            "revoked_at",
            "revocation_reason",
        )


class BadgeRevokeSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=5, max_length=500)


class BadgeEvaluateRequestSerializer(serializers.Serializer):
    student_id = serializers.UUIDField(required=False)
