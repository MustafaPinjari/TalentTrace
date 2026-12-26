from rest_framework import serializers

from .models import EducationRecord, StudentProfile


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
            "career_interests",
            "soft_skills",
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
            "career_interests",
            "soft_skills",
            "is_recruiter_visible",
        )


class EducationRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )

    class Meta:
        model = EducationRecord
        fields = (
            "id",
            "institution",
            "student",
            "student_name",
            "enrollment_number",
            "degree",
            "institution_name",
            "field_of_study",
            "start_year",
            "end_year",
            "grade",
            "is_verified_by_institution",
            "created_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "student",
            "is_verified_by_institution",
            "created_at",
        )

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class EducationRecordCreateSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(required=False)

    class Meta:
        model = EducationRecord
        fields = (
            "student_id",
            "degree",
            "institution_name",
            "field_of_study",
            "start_year",
            "end_year",
            "grade",
        )
