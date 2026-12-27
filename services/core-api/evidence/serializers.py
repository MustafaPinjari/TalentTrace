from rest_framework import serializers

from .models import EvidenceArtifact, EvidenceRevision
from .validators import validate_evidence_attachment


class EvidenceArtifactSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    enrollment_number = serializers.CharField(
        source="student.enrollment_number", read_only=True
    )
    has_attachment = serializers.SerializerMethodField()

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
            "tags",
            "academic_term",
            "course_or_project_code",
            "team_role",
            "original_filename",
            "content_type",
            "file_size_bytes",
            "file_sha256",
            "sha256_fingerprint",
            "scan_status",
            "scan_engine",
            "scan_detail",
            "scanned_at",
            "quarantined_at",
            "storage_backend",
            "storage_object_key",
            "has_attachment",
            "version",
            "verification_status",
            "ai_confidence_score",
            "missing_metadata",
            "ai_analysis_notes",
            "rejection_reason",
            "verified_by",
            "verified_at",
            "is_archived",
            "archived_at",
            "resubmitted_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()

    def get_has_attachment(self, obj) -> bool:
        return bool(obj.attachment and obj.attachment.name)


class EvidenceCreateSerializer(serializers.ModelSerializer):
    claimed_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
        default=list,
    )
    tags = serializers.ListField(
        child=serializers.CharField(max_length=48),
        required=False,
        default=list,
    )
    attachment = serializers.FileField(
        required=False,
        allow_null=True,
        validators=[validate_evidence_attachment],
    )

    class Meta:
        model = EvidenceArtifact
        fields = (
            "kind",
            "title",
            "source_url",
            "summary",
            "claimed_skills",
            "tags",
            "academic_term",
            "course_or_project_code",
            "team_role",
            "attachment",
        )


class EvidenceUpdateSerializer(serializers.ModelSerializer):
    claimed_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
    )
    tags = serializers.ListField(
        child=serializers.CharField(max_length=48),
        required=False,
    )
    attachment = serializers.FileField(
        required=False,
        allow_null=True,
        validators=[validate_evidence_attachment],
    )

    class Meta:
        model = EvidenceArtifact
        fields = (
            "kind",
            "title",
            "source_url",
            "summary",
            "claimed_skills",
            "tags",
            "academic_term",
            "course_or_project_code",
            "team_role",
            "attachment",
        )


class EvidenceRevisionSerializer(serializers.ModelSerializer):
    submitted_by_email = serializers.EmailField(
        source="submitted_by.email", read_only=True, default=""
    )
    has_attachment = serializers.SerializerMethodField()

    class Meta:
        model = EvidenceRevision
        fields = (
            "id",
            "institution",
            "evidence",
            "version_number",
            "kind",
            "title",
            "source_url",
            "summary",
            "claimed_skills",
            "tags",
            "original_filename",
            "content_type",
            "file_size_bytes",
            "file_sha256",
            "sha256_fingerprint",
            "scan_status",
            "storage_object_key",
            "has_attachment",
            "verification_status",
            "rejection_reason",
            "submitted_by",
            "submitted_by_email",
            "created_at",
        )
        read_only_fields = fields

    def get_has_attachment(self, obj) -> bool:
        return bool(obj.attachment and obj.attachment.name)


class EvidenceVerifySerializer(serializers.Serializer):
    verification_status = serializers.ChoiceField(
        choices=[
            EvidenceArtifact.VerificationStatus.VERIFIED,
            EvidenceArtifact.VerificationStatus.FLAGGED,
            EvidenceArtifact.VerificationStatus.REJECTED,
        ]
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    rejection_reason = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        status_val = attrs["verification_status"]
        if status_val in (
            EvidenceArtifact.VerificationStatus.FLAGGED,
            EvidenceArtifact.VerificationStatus.REJECTED,
        ):
            reason = (attrs.get("rejection_reason") or attrs.get("notes") or "").strip()
            if not reason:
                raise serializers.ValidationError(
                    "A reason or officer note is required when flagging or rejecting evidence."
                )
        return attrs
