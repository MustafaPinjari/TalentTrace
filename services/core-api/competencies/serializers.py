from rest_framework import serializers

from .models import CompetencyHistory, CompetencyTaxonomy, SkillCompetency


class CompetencyTaxonomySerializer(serializers.ModelSerializer):
    class Meta:
        model = CompetencyTaxonomy
        fields = (
            "id",
            "institution",
            "skill_name",
            "category",
            "description",
            "benchmark_criteria",
            "created_at",
        )
        read_only_fields = ("id", "institution", "created_at")


class SkillCompetencySerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )
    evidence_count = serializers.SerializerMethodField()

    class Meta:
        model = SkillCompetency
        fields = (
            "id",
            "institution",
            "user",
            "student",
            "student_name",
            "enrollment_number",
            "taxonomy_item",
            "skill_name",
            "category",
            "claimed_level",
            "ai_inferred_level",
            "ai_confidence_score",
            "ai_rationale",
            "verified_level",
            "confidence_score",
            "verification_state",
            "evidence_count",
            "learning_recommendation",
            "verified_by",
            "last_assessment_attempt",
            "reassessment_count",
            "verified_at",
            "expires_at",
            "rejection_reason",
            "appeal_status",
            "appeal_notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()

    def get_evidence_count(self, obj) -> int:
        return obj.evidence_artifacts.count()


class CompetencyHistorySerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="competency.skill_name", read_only=True)
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default="")

    class Meta:
        model = CompetencyHistory
        fields = (
            "id",
            "competency",
            "skill_name",
            "actor",
            "actor_email",
            "actor_type",
            "previous_state",
            "new_state",
            "confidence_score",
            "rationale",
            "evidence_ids",
            "created_at",
        )
        read_only_fields = fields


class CompetencyClaimSerializer(serializers.Serializer):
    skill_name = serializers.CharField(max_length=120)
    category = serializers.CharField(max_length=80, default="Engineering")
    claimed_level = serializers.ChoiceField(
        choices=SkillCompetency.Proficiency.choices,
        default=SkillCompetency.Proficiency.INTERMEDIATE,
    )


class SkillGapRequestSerializer(serializers.Serializer):
    target_role = serializers.CharField(max_length=160, default="Backend Engineer")
    required_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
        default=list,
    )
    drive_id = serializers.UUIDField(required=False)
    student_id = serializers.UUIDField(required=False)


class SkillGapResponseSerializer(serializers.Serializer):
    target_role = serializers.CharField()
    matched_skills = serializers.ListField(child=serializers.CharField())
    missing_skills = serializers.ListField(child=serializers.CharField())
    readiness_score = serializers.IntegerField()
    learning_path = serializers.ListField(child=serializers.DictField())
    gap_details = serializers.ListField(child=serializers.DictField(), required=False)
    inference_mode = serializers.CharField(required=False)
    requires_human_approval = serializers.BooleanField()
