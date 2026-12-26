from rest_framework import serializers

from .models import AssessmentAttempt, AssessmentQuestion, PracticalAssessment


class AssessmentQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentQuestion
        fields = (
            "id",
            "order",
            "title",
            "prompt",
            "question_type",
            "starter_code",
            "max_score",
        )
        read_only_fields = ("id",)


class PracticalAssessmentSerializer(serializers.ModelSerializer):
    questions = AssessmentQuestionSerializer(many=True, read_only=True)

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
            "questions",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "institution", "questions", "created_at")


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
            "submitted_answers",
            "execution_mode",
            "score",
            "status",
            "evaluator_notes",
            "reviewed_by",
            "submitted_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class AssessmentSubmitSerializer(serializers.Serializer):
    assessment_id = serializers.UUIDField()
    submission_url = serializers.URLField(required=False, allow_blank=True, default="")
    submission_notes = serializers.CharField()
    submitted_answers = serializers.DictField(required=False, default=dict)


class AssessmentReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            AssessmentAttempt.Status.PASSED,
            AssessmentAttempt.Status.NEEDS_WORK,
        ]
    )
    score = serializers.IntegerField(min_value=0, max_value=100)
    evaluator_notes = serializers.CharField(required=False, allow_blank=True, default="")
