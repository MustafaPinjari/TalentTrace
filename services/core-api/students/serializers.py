from rest_framework import serializers

from .models import StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "institution",
            "user",
            "user_email",
            "full_name",
            "enrollment_number",
            "department",
            "graduation_year",
            "cgpa",
            "github_username",
            "portfolio_url",
            "bio",
            "is_recruiter_visible",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "institution", "user", "created_at", "updated_at")

    def get_full_name(self, obj) -> str:
        return obj.user.get_display_name()


class StudentProfileUpdateSerializer(serializers.ModelSerializer):
    """Fields a student is permitted to self-manage (academic fields remain read-only)."""

    class Meta:
        model = StudentProfile
        fields = (
            "github_username",
            "portfolio_url",
            "bio",
            "is_recruiter_visible",
        )
