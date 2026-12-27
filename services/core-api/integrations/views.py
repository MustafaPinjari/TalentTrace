import hashlib
from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from evidence.models import EvidenceArtifact
from evidence.views import _sync_claimed_skills_to_competencies
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .crypto import (
    decrypt_token,
    encrypt_token,
    extract_oauth_state_nonce,
    sign_oauth_state,
)
from .github_client import (
    GitHubApiError,
    GitHubConfigurationError,
    build_authorize_url,
    exchange_code_for_token,
    fetch_github_user,
    fetch_repo_commit_signals,
    fetch_user_repositories,
    is_github_oauth_configured,
)
from .models import GitHubConnection, GitHubOAuthNonce, GitHubRepoEvidence
from .serializers import GitHubConnectionSerializer, GitHubRepoEvidenceSerializer


class GitHubCallbackSerializer(serializers.Serializer):
    code = serializers.CharField()
    state = serializers.CharField()


class GitHubLinkRepoSerializer(serializers.Serializer):
    repo_full_name = serializers.CharField(max_length=255)
    create_evidence = serializers.BooleanField(default=True)


class GitHubStatusView(TenantScopedViewMixin, APIView):
    """Returns student's GitHub connection status & linked repository signals."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("evidence.view")]

    @extend_schema(operation_id="v1_github_status")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        if membership.role == MembershipRole.STUDENT:
            student = get_object_or_404(
                StudentProfile, institution_id=membership.institution_id, user=request.user
            )
            conn = GitHubConnection.objects.filter(
                institution_id=membership.institution_id, student=student
            ).first()
            repos = GitHubRepoEvidence.objects.filter(
                institution_id=membership.institution_id, student=student
            )
        elif membership.role == MembershipRole.RECRUITER:
            conn = None
            repos = GitHubRepoEvidence.objects.filter(
                institution_id=membership.institution_id,
                student__is_recruiter_visible=True,
                is_private=False,
                linked_evidence__verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            )
        else:
            conn = None
            repos = GitHubRepoEvidence.objects.filter(institution_id=membership.institution_id)

        return Response(
            {
                "oauth_configured": is_github_oauth_configured(),
                "connection": GitHubConnectionSerializer(conn).data if conn else None,
                "repositories": GitHubRepoEvidenceSerializer(repos, many=True).data,
            }
        )


class GitHubAuthorizeView(TenantScopedViewMixin, APIView):
    """Generates signed CSRF-protected GitHub OAuth authorization URL."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_authorize")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        state = sign_oauth_state(str(request.user.id), str(membership.institution_id))
        nonce = extract_oauth_state_nonce(state, str(request.user.id), str(membership.institution_id))
        if nonce:
            GitHubOAuthNonce.objects.create(
                institution=membership.institution,
                user=request.user,
                nonce_hash=hashlib.sha256(nonce.encode("utf-8")).hexdigest(),
                expires_at=timezone.now() + timedelta(minutes=10),
            )
        try:
            url = build_authorize_url(state)
        except GitHubConfigurationError as exc:
            return Response(
                {"detail": str(exc), "oauth_configured": False},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"authorize_url": url, "state": state, "scope": "read:user public_repo"})


class GitHubCallbackView(TenantScopedViewMixin, APIView):
    """Completes GitHub OAuth callback, enforces single-use nonce replay protection, and logs audit event."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_callback")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        serializer = GitHubCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"]
        state = serializer.validated_data["state"]

        nonce = extract_oauth_state_nonce(state, str(request.user.id), str(membership.institution_id))
        if not nonce:
            raise PermissionDenied("Invalid or expired GitHub OAuth state parameter.")

        nonce_hash = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        now = timezone.now()
        with transaction.atomic():
            nonce_row = GitHubOAuthNonce.objects.filter(
                institution_id=membership.institution_id,
                user=request.user,
                nonce_hash=nonce_hash,
            ).first()
            if nonce_row is not None:
                if nonce_row.consumed_at is not None or nonce_row.expires_at < now:
                    raise PermissionDenied("GitHub OAuth state has already been consumed or expired.")
                nonce_row.consumed_at = now
                nonce_row.save(update_fields=["consumed_at"])
            else:
                # Defense-in-depth for externally minted valid HMAC state tokens: record consumed immediately
                GitHubOAuthNonce.objects.create(
                    institution=membership.institution,
                    user=request.user,
                    nonce_hash=nonce_hash,
                    expires_at=now + timedelta(minutes=10),
                    consumed_at=now,
                )

        try:
            token_data = exchange_code_for_token(code)
            access_token = token_data["access_token"]
            gh_user = fetch_github_user(access_token)
        except GitHubConfigurationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except GitHubApiError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        conn, _ = GitHubConnection.objects.update_or_create(
            institution=membership.institution,
            student=student,
            defaults={
                "user": request.user,
                "github_user_id": str(gh_user.get("id", "")),
                "github_login": str(gh_user.get("login", "")),
                "avatar_url": str(gh_user.get("avatar_url", "")),
                "scope": str(token_data.get("scope", "read:user public_repo")),
                "token_encrypted": encrypt_token(access_token),
                "is_active": True,
                "revoked_at": None,
            },
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="github.connected",
            entity_type="GitHubConnection",
            entity_id=str(conn.id),
            summary=f"Connected GitHub account @{conn.github_login} for {student.enrollment_number}",
        )
        return Response(GitHubConnectionSerializer(conn).data)


class GitHubDisconnectView(TenantScopedViewMixin, APIView):
    """Revokes and clears stored GitHub OAuth token."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_disconnect")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        conn = GitHubConnection.objects.filter(
            institution_id=membership.institution_id, student=student
        ).first()
        if conn:
            conn.token_encrypted = ""
            conn.is_active = False
            conn.revoked_at = timezone.now()
            conn.save(update_fields=["token_encrypted", "is_active", "revoked_at", "updated_at"])
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="github.disconnected",
                entity_type="GitHubConnection",
                entity_id=str(conn.id),
                summary=f"Disconnected GitHub account @{conn.github_login}",
            )
        return Response({"detail": "GitHub connection revoked."})


class GitHubRepositoriesView(TenantScopedViewMixin, APIView):
    """Lists student's public GitHub repositories or links one into EvidenceVault (advisory)."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_repos_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        conn = GitHubConnection.objects.filter(
            institution_id=membership.institution_id, student=student, is_active=True
        ).first()
        if not conn or not conn.token_encrypted:
            return Response(
                {"detail": "No active GitHub connection for this student."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = decrypt_token(conn.token_encrypted)
            repos = fetch_user_repositories(token)
        except (ValueError, GitHubApiError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"repositories": repos})


class GitHubLinkRepoView(TenantScopedViewMixin, APIView):
    """Inspects commits & links a GitHub repository into EvidenceArtifact without auto-verifying."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_repo_link")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        conn = GitHubConnection.objects.filter(
            institution_id=membership.institution_id, student=student, is_active=True
        ).first()
        if not conn or not conn.token_encrypted:
            return Response(
                {"detail": "Connect an active GitHub account before linking repositories."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = GitHubLinkRepoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        repo_name = serializer.validated_data["repo_full_name"].strip()

        try:
            token = decrypt_token(conn.token_encrypted)
            signals = fetch_repo_commit_signals(token, repo_name, conn.github_login)
        except (ValueError, GitHubApiError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        linked_ev = None
        if serializer.validated_data["create_evidence"]:
            linked_ev = EvidenceArtifact.objects.create(
                institution=membership.institution,
                user=request.user,
                student=student,
                kind=EvidenceArtifact.Kind.REPOSITORY,
                title=f"GitHub: {signals['repo_full_name']}",
                source_url=signals["repo_url"],
                summary=signals["advisory_notes"],
                claimed_skills=signals["detected_signals"],
                verification_status=EvidenceArtifact.VerificationStatus.ANALYZED,
                ai_analysis_notes={
                    "detected_signals": signals["detected_signals"],
                    "author_commit_count": signals["author_commit_count"],
                    "commit_count": signals["commit_count"],
                    "requires_human_approval": True,
                },
            )
            linked_ev.snapshot_revision(submitted_by=request.user)
            _sync_claimed_skills_to_competencies(
                institution=membership.institution,
                student=student,
                user=request.user,
                artifact=linked_ev,
            )

        repo_ev, _ = GitHubRepoEvidence.objects.update_or_create(
            institution=membership.institution,
            student=student,
            repo_full_name=signals["repo_full_name"],
            defaults={
                "connection": conn,
                "linked_evidence": linked_ev,
                "repo_url": signals["repo_url"],
                "default_branch": signals["default_branch"],
                "primary_language": signals["primary_language"],
                "is_private": False,
                "stars_count": signals["stars_count"],
                "commit_count": signals["commit_count"],
                "author_commit_count": signals["author_commit_count"],
                "pr_count": signals.get("pr_count", 0),
                "merged_pr_count": signals.get("merged_pr_count", 0),
                "recent_commits_summary": signals["recent_commits_summary"],
                "recent_prs_summary": signals.get("recent_prs_summary", []),
                "detected_signals": signals["detected_signals"],
                "advisory_notes": signals["advisory_notes"],
            },
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="github.repo_linked",
            entity_type="GitHubRepoEvidence",
            entity_id=str(repo_ev.id),
            summary=f"Linked GitHub repository {repo_ev.repo_full_name} (advisory review required)",
        )
        return Response(GitHubRepoEvidenceSerializer(repo_ev).data, status=status.HTTP_201_CREATED)


class GitHubSyncRepoView(TenantScopedViewMixin, APIView):
    """Enqueues or runs commit & PR signal refresh for a linked repository."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("github.connect")]

    @extend_schema(operation_id="v1_github_repo_sync")
    def post(self, request, institution_id, repo_id):
        from ops.queue import enqueue_job

        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        repo_ev = get_object_or_404(
            GitHubRepoEvidence,
            id=repo_id,
            institution_id=membership.institution_id,
            student=student,
        )
        job = enqueue_job(
            institution=membership.institution,
            job_type="github_sync",
            idempotency_key=f"github_sync:{repo_ev.id}:{int(timezone.now().timestamp() // 60)}",
            payload={"repo_evidence_id": str(repo_ev.id)},
            created_by=request.user,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        return Response({"queued": True, "job_id": str(job.id), "status": job.status})


class SISConnectorStatusView(TenantScopedViewMixin, APIView):
    """Configures and inspects institutional SIS/ERP connectors & recent sync runs."""

    permission_by_method = {
        "GET": "student.profile.view_all",
        "POST": "institution.membership.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]

    @extend_schema(operation_id="v1_sis_status")
    def get(self, request, institution_id):
        from .models import SISConnectorConfig, SISSyncRun

        membership = self.get_verified_membership()
        connector = SISConnectorConfig.objects.filter(institution_id=membership.institution_id).first()
        runs = SISSyncRun.objects.filter(institution_id=membership.institution_id)[:20]
        return Response(
            {
                "connector": (
                    {
                        "id": str(connector.id),
                        "name": connector.name,
                        "connector_type": connector.connector_type,
                        "base_url": connector.base_url,
                        "auto_reconcile": connector.auto_reconcile,
                        "is_active": connector.is_active,
                        "last_synced_at": connector.last_synced_at.isoformat() if connector.last_synced_at else None,
                    }
                    if connector
                    else None
                ),
                "runs": [
                    {
                        "id": str(r.id),
                        "status": r.status,
                        "records_received": r.records_received,
                        "records_matched": r.records_matched,
                        "records_updated": r.records_updated,
                        "discrepancies": r.discrepancies,
                        "summary": r.summary,
                        "created_at": r.created_at.isoformat(),
                    }
                    for r in runs
                ],
            }
        )

    @extend_schema(operation_id="v1_sis_configure")
    def post(self, request, institution_id):
        from .models import SISConnectorConfig

        membership = self.get_verified_membership()
        defaults = {
            "name": (request.data.get("name") or "Institutional SIS")[:120],
            "connector_type": request.data.get("connector_type") or SISConnectorConfig.ConnectorType.CSV_BATCH,
            "base_url": (request.data.get("base_url") or "").strip(),
            "auto_reconcile": bool(request.data.get("auto_reconcile", False)),
            "is_active": bool(request.data.get("is_active", True)),
        }
        raw_token = (request.data.get("auth_token") or "").strip()
        if raw_token:
            defaults["auth_token_encrypted"] = encrypt_token(raw_token)
        connector, _ = SISConnectorConfig.objects.update_or_create(
            institution=membership.institution,
            defaults=defaults,
        )
        return Response(
            {
                "id": str(connector.id),
                "name": connector.name,
                "connector_type": connector.connector_type,
                "base_url": connector.base_url,
                "auto_reconcile": connector.auto_reconcile,
                "is_active": connector.is_active,
            }
        )


class SISReconcileView(TenantScopedViewMixin, APIView):
    """Runs SIS/ERP CSV or REST roster reconciliation within the verified institution."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("institution.membership.manage")]

    @extend_schema(operation_id="v1_sis_reconcile")
    def post(self, request, institution_id):
        from .models import SISConnectorConfig
        from .sis_erp import fetch_sis_rest_records, parse_sis_csv, parse_sis_xlsx, reconcile_sis_records

        membership = self.get_verified_membership()
        connector = SISConnectorConfig.objects.filter(institution_id=membership.institution_id).first()
        apply_updates = str(request.data.get("apply_updates", False)).lower() in {"1", "true", "yes"}
        csv_text = request.data.get("csv_data")
        json_records = request.data.get("records")
        uploaded = request.FILES.get("file")

        if isinstance(json_records, list):
            records = list(json_records)
        elif uploaded is not None:
            raw_bytes = uploaded.read()
            fname = (uploaded.name or "").lower()
            if fname.endswith(".xlsx"):
                records = parse_sis_xlsx(raw_bytes)
            else:
                records = parse_sis_csv(raw_bytes.decode("utf-8", errors="replace"))
        elif isinstance(csv_text, str) and csv_text.strip():
            records = parse_sis_csv(csv_text)
        elif connector and connector.connector_type == SISConnectorConfig.ConnectorType.REST_JSON:
            try:
                records = fetch_sis_rest_records(connector)
            except (ValueError, RuntimeError) as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        else:
            return Response(
                {"detail": "Provide csv_data, file (.csv/.xlsx), records list, or configure a REST SIS connector."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        run = reconcile_sis_records(
            institution=membership.institution,
            actor=request.user,
            connector=connector,
            records=records,
            apply_updates=apply_updates,
        )
        return Response(
            {
                "id": str(run.id),
                "status": run.status,
                "records_received": run.records_received,
                "records_matched": run.records_matched,
                "records_updated": run.records_updated,
                "discrepancies": run.discrepancies,
                "summary": run.summary,
            }
        )
