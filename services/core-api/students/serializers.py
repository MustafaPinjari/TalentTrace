from decimal import Decimal

from rest_framework import serializers

from .models import Department, EducationRecord, StudentImportBatch, StudentProfile


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = (
            "id",
            "institution",
            "code",
            "name",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "institution", "created_at", "updated_at")


class DepartmentWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("code", "name", "is_active")

    def validate_code(self, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise serializers.ValidationError("Department code is required.")
        return cleaned

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Department name is required.")
        return cleaned


class StudentProfileSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.SerializerMethodField()
    department_code = serializers.CharField(
        source="department_ref.code", read_only=True, default=""
    )
    has_profile_photo = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "institution",
            "user",
            "user_email",
            "full_name",
            "department_ref",
            "department_code",
            "enrollment_number",
            "department",
            "graduation_year",
            "cgpa",
            "status",
            "github_username",
            "linkedin_url",
            "portfolio_url",
            "has_profile_photo",
            "identity_verified",
            "identity_verified_at",
            "bio",
            "career_interests",
            "soft_skills",
            "is_recruiter_visible",
            "onboarded_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "user",
            "identity_verified",
            "identity_verified_at",
            "onboarded_at",
            "created_at",
            "updated_at",
        )

    def get_full_name(self, obj) -> str:
        return obj.user.get_display_name()

    def get_has_profile_photo(self, obj) -> bool:
        return bool(obj.profile_photo and obj.profile_photo.name)


class StudentProfileUpdateSerializer(serializers.ModelSerializer):
    """Fields a student is permitted to self-manage (academic fields remain read-only)."""

    class Meta:
        model = StudentProfile
        fields = (
            "github_username",
            "linkedin_url",
            "portfolio_url",
            "bio",
            "career_interests",
            "soft_skills",
            "is_recruiter_visible",
        )


class StudentOnboardSerializer(serializers.Serializer):
    """Self-onboarding payload for an authenticated active student member."""

    enrollment_number = serializers.CharField(max_length=64)
    department_ref = serializers.UUIDField(required=False, allow_null=True)
    department = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    graduation_year = serializers.IntegerField(min_value=2000, max_value=2100, default=2026)
    github_username = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    linkedin_url = serializers.URLField(required=False, allow_blank=True, default="")
    portfolio_url = serializers.URLField(required=False, allow_blank=True, default="")
    bio = serializers.CharField(required=False, allow_blank=True, default="")
    career_interests = serializers.ListField(
        child=serializers.CharField(max_length=80), required=False, default=list
    )
    soft_skills = serializers.ListField(
        child=serializers.CharField(max_length=80), required=False, default=list
    )

    def validate(self, attrs):
        if not attrs.get("department_ref") and not attrs.get("department", "").strip():
            raise serializers.ValidationError(
                "Either department_ref or department name is required."
            )
        attrs["enrollment_number"] = attrs["enrollment_number"].strip()
        return attrs


class StudentCreateSerializer(serializers.Serializer):
    """Staff onboarding payload allowing T&P Officers to provision student profiles."""

    user_id = serializers.UUIDField(required=False)
    email = serializers.EmailField(required=False)
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    enrollment_number = serializers.CharField(max_length=64)
    department_ref = serializers.UUIDField(required=False, allow_null=True)
    department = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    graduation_year = serializers.IntegerField(min_value=2000, max_value=2100, default=2026)
    cgpa = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
        default=Decimal("0.00"),
    )
    status = serializers.ChoiceField(
        choices=StudentProfile.Status.choices,
        default=StudentProfile.Status.ACTIVE,
    )
    is_recruiter_visible = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if not attrs.get("user_id") and not attrs.get("email"):
            raise serializers.ValidationError("Provide either user_id or email for the student.")
        if not attrs.get("department_ref") and not attrs.get("department", "").strip():
            raise serializers.ValidationError(
                "Either department_ref or department name is required."
            )
        attrs["enrollment_number"] = attrs["enrollment_number"].strip()
        if attrs.get("email"):
            attrs["email"] = attrs["email"].strip().lower()
        return attrs


class StudentAcademicUpdateSerializer(serializers.ModelSerializer):
    """Institution-verified academic fields managed strictly by T&P Officers."""

    department_ref = serializers.UUIDField(required=False, allow_null=True)
    cgpa = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
        required=False,
    )
    graduation_year = serializers.IntegerField(
        min_value=2000, max_value=2100, required=False
    )

    class Meta:
        model = StudentProfile
        fields = (
            "enrollment_number",
            "department_ref",
            "department",
            "graduation_year",
            "cgpa",
            "status",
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


class EducationRecordUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationRecord
        fields = (
            "degree",
            "institution_name",
            "field_of_study",
            "start_year",
            "end_year",
            "grade",
            "is_verified_by_institution",
        )


class StudentImportBatchSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.EmailField(
        source="uploaded_by.email", read_only=True, default=""
    )

    class Meta:
        model = StudentImportBatch
        fields = (
            "id",
            "institution",
            "uploaded_by",
            "uploaded_by_email",
            "filename",
            "total_rows",
            "created_count",
            "updated_count",
            "error_count",
            "errors_summary",
            "status",
            "created_at",
        )
        read_only_fields = fields


class StudentImportUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    dry_run = serializers.BooleanField(required=False, default=True)


class StudentDigitalIdPrivacySerializer(serializers.Serializer):
    show_photo_publicly = serializers.BooleanField(required=False)
    show_social_links_publicly = serializers.BooleanField(required=False)


class DigitalCredentialManageSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=[
            ("verify_identity", "Verify Student Identity"),
            ("unverify_identity", "Unverify Student Identity"),
            ("revoke", "Revoke Digital Credential"),
            ("restore", "Restore Digital Credential"),
            ("set_expiry", "Set Expiry Timestamp"),
        ]
    )
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
