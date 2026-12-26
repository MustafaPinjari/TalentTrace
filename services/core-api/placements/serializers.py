from rest_framework import serializers

from .models import DriveApplication, PlacementDrive


class PlacementDriveSerializer(serializers.ModelSerializer):
    applications_count = serializers.SerializerMethodField()

    class Meta:
        model = PlacementDrive
        fields = (
            "id",
            "institution",
            "company_name",
            "role_title",
            "description",
            "required_skills",
            "min_cgpa",
            "location",
            "package_lpa",
            "status",
            "created_by",
            "is_recruiter_visible",
            "applications_count",
            "created_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "created_by",
            "applications_count",
            "created_at",
        )

    def get_applications_count(self, obj) -> int:
        return obj.applications.count()


class PlacementDriveCreateSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
        default=list,
    )

    class Meta:
        model = PlacementDrive
        fields = (
            "company_name",
            "role_title",
            "description",
            "required_skills",
            "min_cgpa",
            "location",
            "package_lpa",
            "is_recruiter_visible",
        )


class PlacementDriveUpdateSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
    )

    class Meta:
        model = PlacementDrive
        fields = (
            "company_name",
            "role_title",
            "description",
            "required_skills",
            "min_cgpa",
            "location",
            "package_lpa",
            "status",
            "is_recruiter_visible",
        )


class DriveApplicationSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )
    department = serializers.CharField(source="student.department", read_only=True)
    cgpa = serializers.DecimalField(
        source="student.cgpa", max_digits=4, decimal_places=2, read_only=True
    )
    is_recruiter_consented = serializers.BooleanField(
        source="student.is_recruiter_visible", read_only=True
    )
    drive_title = serializers.SerializerMethodField()
    decided_by_email = serializers.EmailField(
        source="decided_by.email", read_only=True, default=""
    )

    class Meta:
        model = DriveApplication
        fields = (
            "id",
            "institution",
            "drive",
            "drive_title",
            "user",
            "student",
            "student_name",
            "enrollment_number",
            "department",
            "cgpa",
            "is_recruiter_consented",
            "ai_advisory_score",
            "ai_advisory_rationale",
            "human_decision",
            "decided_by",
            "decided_by_email",
            "decision_reason",
            "decided_at",
            "created_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()

    def get_drive_title(self, obj) -> str:
        return f"{obj.drive.company_name} — {obj.drive.role_title}"


class HumanDecisionSerializer(serializers.Serializer):
    human_decision = serializers.ChoiceField(
        choices=[
            DriveApplication.HumanDecision.APPROVED,
            DriveApplication.HumanDecision.REJECTED,
        ]
    )
    decision_reason = serializers.CharField(min_length=3)
