from rest_framework import serializers

from .models import AssessmentAttempt, PracticalAssessment


class PracticalAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticalAssessment
        fields = (
            "id",
            "institution",
            "title",
            "target_skill",
            "difficulty",
            "prompt_spec",
            "evaluation_rubric",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "institution", "created_at")


class PracticalAssessmentCreateSerializer(serializers.ModelSerializer):
    evaluation_rubric = serializers.ListField(
        child=serializers.CharField(max_length=200),
        required=False,
        default=list,
    )

    class Meta:
        model = PracticalAssessment
        fields = ("title", "target_skill", "difficulty", "prompt_spec", "evaluation_rubric")


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    assessment_title = serializers.CharField(source="assessment.title", read_only=True)
    target_skill = serializers.CharField(source="assessment.target_skill", read_only=True)
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )

    class Meta:
        model = AssessmentAttempt
        fields = (
            "id",
            "institution",
            "assessment",
            "assessment_title",
            "target_skill",
            "user",
            "student",
            "student_name",
            "enrollment_number",
            "submission_url",
            "submission_notes",
            "score",
            "status",
            "evaluator_notes",
            "reviewed_by",
            "submitted_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "user",
            "student",
            "score",
            "status",
            "evaluator_notes",
            "reviewed_by",
            "submitted_at",
            "created_at",
            "updated_at",
        )

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class AssessmentSubmitSerializer(serializers.Serializer):
    assessment_id = serializers.UUIDField()
    submission_url = serializers.URLField(required=False, allow_blank=True, default="")
    submission_notes = serializers.CharField()


class AssessmentReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            AssessmentAttempt.Status.PASSED,
            AssessmentAttempt.Status.NEEDS_WORK,
        ]
    )
    score = serializers.IntegerField(min_value=0, max_value=100)
    evaluator_notes = serializers.CharField(required=False, allow_blank=True, default="")
