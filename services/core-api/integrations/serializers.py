from rest_framework import serializers

from .models import GitHubConnection, GitHubRepoEvidence


class GitHubConnectionSerializer(serializers.ModelSerializer):
    """Exposes non-secret connection status; never includes token_encrypted."""

    class Meta:
        model = GitHubConnection
        fields = (
            "id",
            "github_user_id",
            "github_login",
            "avatar_url",
            "scope",
            "is_active",
            "connected_at",
            "revoked_at",
        )
        read_only_fields = fields


class GitHubRepoEvidenceSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = GitHubRepoEvidence
        fields = (
            "id",
            "student",
            "student_name",
            "linked_evidence",
            "repo_full_name",
            "repo_url",
            "default_branch",
            "primary_language",
            "stars_count",
            "commit_count",
            "author_commit_count",
            "pr_count",
            "merged_pr_count",
            "recent_commits_summary",
            "recent_prs_summary",
            "detected_signals",
            "advisory_notes",
            "synced_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj) -> str:
        return obj.student.user.get_display_name()
