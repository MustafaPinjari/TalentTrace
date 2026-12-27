from rest_framework import serializers

from tenants.models import MembershipRole

from .models import (
    AssessmentAssignment,
    AssessmentAttempt,
    AssessmentQuestion,
    PracticalAssessment,
    QuestionBankItem,
)


class QuestionBankItemSerializer(serializers.ModelSerializer):
    """Full QuestionBank serializer for T&P Officers & University Admins."""

    class Meta:
        model = QuestionBankItem
        fields = (
            "id",
            "institution",
            "taxonomy_item",
            "skill_name",
            "subskill",
            "difficulty",
            "question_type",
            "title",
            "prompt_template",
            "parameter_pool",
            "starter_code",
            "expected_outcomes",
            "evaluation_rubric",
            "hidden_test_suite",
            "runtime",
            "time_limit_seconds",
            "max_marks",
            "weight",
            "version",
            "is_active",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "institution", "created_by", "created_at", "updated_at")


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


class AssessmentAssignmentSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )
    assessment_title = serializers.CharField(
        source="assessment.title", read_only=True, default=""
    )

    class Meta:
        model = AssessmentAssignment
        fields = (
            "id",
            "institution",
            "student",
            "student_name",
            "enrollment_number",
            "competency",
            "evidence_artifact",
            "assessment",
            "assessment_title",
            "target_skill",
            "difficulty",
            "question_count",
            "time_limit_seconds",
            "max_attempts",
            "attempts_used",
            "trigger_reason",
            "status",
            "due_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    """Role-safe serializer: never exposes hidden_test_snapshot or peer plagiarism details to students."""

    assessment_title = serializers.CharField(source="assessment.title", read_only=True)
    target_skill = serializers.CharField(source="assessment.target_skill", read_only=True)
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )
    plagiarism_details = serializers.SerializerMethodField()

    class Meta:
        model = AssessmentAttempt
        fields = (
            "id",
            "institution",
            "assignment",
            "assessment",
            "assessment_title",
            "target_skill",
            "user",
            "student",
            "student_name",
            "enrollment_number",
            "attempt_number",
            "config_version",
            "question_snapshot",
            "time_limit_seconds",
            "started_at",
            "expires_at",
            "submission_url",
            "submission_notes",
            "submitted_code",
            "submitted_answers",
            "submission_sha256",
            "execution_mode",
            "environment_version",
            "duration_ms",
            "deterministic_score",
            "weighted_breakdown",
            "runner_job_id",
            "runner_result",
            "plagiarism_score",
            "plagiarism_details",
            "integrity_telemetry",
            "integrity_flags",
            "integrity_status",
            "code_defense_questions",
            "code_defense_answers",
            "code_defense_evaluation",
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

    def get_plagiarism_details(self, obj) -> dict:
        role = self.context.get("viewer_role")
        if role == MembershipRole.TP_OFFICER:
            return obj.plagiarism_signals or {}
        if role == MembershipRole.UNIVERSITY_ADMIN:
            sig = dict(obj.plagiarism_signals or {})
            sig.pop("matched_references", None)
            return sig
        return {
            "advisory_flag": bool((obj.plagiarism_signals or {}).get("advisory_flag")),
            "note": "Integrity review details are restricted to institutional verification officers.",
        }


class AssessmentSubmitSerializer(serializers.Serializer):
    assessment_id = serializers.UUIDField(required=False)
    submission_url = serializers.URLField(required=False, allow_blank=True, default="")
    submission_notes = serializers.CharField(required=False, allow_blank=True, default="")
    submitted_code = serializers.CharField(required=False, allow_blank=True, default="")
    submitted_answers = serializers.DictField(required=False, default=dict)
    integrity_telemetry = serializers.DictField(required=False, default=dict)


class AssessmentDefenseSubmitSerializer(serializers.Serializer):
    answers = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
    )


class AssessmentReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            AssessmentAttempt.Status.PASSED,
            AssessmentAttempt.Status.NEEDS_WORK,
        ]
    )
    score = serializers.IntegerField(min_value=0, max_value=100)
    evaluator_notes = serializers.CharField(required=False, allow_blank=True, default="")
    require_reassessment = serializers.BooleanField(required=False, default=False)
