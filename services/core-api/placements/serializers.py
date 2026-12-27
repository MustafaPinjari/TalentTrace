from decimal import Decimal

from rest_framework import serializers

from .models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer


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
    min_cgpa = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
        default=Decimal("0.00"),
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
    min_cgpa = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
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


class InterviewRoundSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(source="student.enrollment_number", read_only=True)
    company_name = serializers.CharField(source="drive.company_name", read_only=True)
    role_title = serializers.CharField(source="drive.role_title", read_only=True)

    class Meta:
        model = InterviewRound
        fields = (
            "id",
            "institution",
            "application",
            "drive",
            "company_name",
            "role_title",
            "student",
            "student_name",
            "enrollment_number",
            "round_number",
            "stage",
            "status",
            "scheduled_at",
            "duration_minutes",
            "location_or_link",
            "interviewer_name",
            "interviewer_email",
            "notes",
            "technical_score",
            "recommendation",
            "feedback",
            "history",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class InterviewScheduleSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    round_number = serializers.IntegerField(min_value=1, max_value=10, default=1)
    stage = serializers.ChoiceField(choices=InterviewRound.Stage.choices, default=InterviewRound.Stage.TECHNICAL)
    scheduled_at = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(min_value=15, max_value=240, default=45)
    location_or_link = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    interviewer_name = serializers.CharField(max_length=160)
    interviewer_email = serializers.EmailField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class InterviewActionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=InterviewRound.Status.choices, required=False)
    scheduled_at = serializers.DateTimeField(required=False)
    location_or_link = serializers.CharField(max_length=255, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    technical_score = serializers.IntegerField(min_value=0, max_value=100, required=False)
    recommendation = serializers.ChoiceField(choices=InterviewRound.Recommendation.choices, required=False)
    feedback = serializers.CharField(required=False, allow_blank=True)


class PlacementOfferSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(source="student.enrollment_number", read_only=True)
    company_name = serializers.CharField(source="drive.company_name", read_only=True)

    class Meta:
        model = PlacementOffer
        fields = (
            "id",
            "institution",
            "application",
            "drive",
            "company_name",
            "student",
            "student_name",
            "enrollment_number",
            "role_title",
            "compensation_lpa",
            "compensation_details",
            "joining_date",
            "expires_at",
            "status",
            "offered_by",
            "approved_by",
            "decision_notes",
            "status_history",
            "responded_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class OfferCreateSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    role_title = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    compensation_lpa = serializers.CharField(max_length=64)
    compensation_details = serializers.CharField(required=False, allow_blank=True, default="")
    joining_date = serializers.DateField(required=False, allow_null=True)
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
    decision_notes = serializers.CharField(required=False, allow_blank=True, default="")


class OfferActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["submit_for_approval", "approve_and_release", "accept", "reject", "withdraw"]
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
