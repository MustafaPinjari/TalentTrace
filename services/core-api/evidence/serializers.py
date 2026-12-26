from rest_framework import serializers

from .models import EvidenceArtifact


class EvidenceArtifactSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )

    class Meta:
        model = EvidenceArtifact
        fields = (
            "id",
            "institution",
            "user",
            "student",
            "student_name",
            "enrollment_number",
            "kind",
            "title",
            "source_url",
            "summary",
            "claimed_skills",
            "sha256_fingerprint",
            "verification_status",
            "ai_analysis_notes",
            "verified_by",
            "verified_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "institution",
            "user",
            "student",
            "sha256_fingerprint",
            "verification_status",
            "ai_analysis_notes",
            "verified_by",
            "verified_at",
            "created_at",
            "updated_at",
        )

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()


class EvidenceCreateSerializer(serializers.ModelSerializer):
    claimed_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
        default=list,
    )

    class Meta:
        model = EvidenceArtifact
        fields = ("kind", "title", "source_url", "summary", "claimed_skills")


class EvidenceVerifySerializer(serializers.Serializer):
    verification_status = serializers.ChoiceField(
        choices=[
            EvidenceArtifact.VerificationStatus.VERIFIED,
            EvidenceArtifact.VerificationStatus.FLAGGED,
        ]
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
