from rest_framework import serializers

from .models import SkillCompetency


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
            "skill_name",
            "category",
            "claimed_level",
            "verified_level",
            "confidence_score",
            "verification_state",
            "evidence_count",
            "learning_recommendation",
            "verified_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "user",
            "student",
            "verified_by",
            "created_at",
            "updated_at",
        )

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()

    def get_evidence_count(self, obj) -> int:
        return obj.evidence_artifacts.count()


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
    requires_human_approval = serializers.BooleanField()
