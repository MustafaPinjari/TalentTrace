"""Phase 3C GitHub OAuth encryption, CSRF state, mock callback, and revocation tests."""

from unittest.mock import patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from integrations.crypto import decrypt_token, encrypt_token, sign_oauth_state, verify_oauth_state
from integrations.models import GitHubConnection
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class GitHubIntegrationTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar GH", slug="q-gh", code="QGH")
        self.stu_user = User.objects.create_user(email="stu@qgh.edu", password="Password!123")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.stu_user, role=MembershipRole.STUDENT
            )
            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu_user,
                enrollment_number="QGH01",
                department="CS",
                graduation_year=2026,
            )

    def test_token_encryption_and_oauth_state_validation(self) -> None:
        raw = "gho_secret_sample_token_12345"
        enc = encrypt_token(raw)
        self.assertNotIn(raw, enc)
        self.assertEqual(decrypt_token(enc), raw)

        state = sign_oauth_state(str(self.stu_user.id), str(self.inst.id))
        self.assertTrue(verify_oauth_state(state, str(self.stu_user.id), str(self.inst.id)))
        self.assertFalse(verify_oauth_state(state, "other-user", str(self.inst.id)))

    def test_unconfigured_oauth_returns_503_and_configured_flow_works(self) -> None:
        self.client.force_authenticate(user=self.stu_user)
        with override_settings(GITHUB_CLIENT_ID="", GITHUB_CLIENT_SECRET=""):
            unconf = self.client.get(
                f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/authorize/"
            )
            self.assertEqual(unconf.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        with override_settings(GITHUB_CLIENT_ID="demo-cid", GITHUB_CLIENT_SECRET="demo-secret"):
            auth_res = self.client.get(
                f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/authorize/"
            )
            self.assertEqual(auth_res.status_code, status.HTTP_200_OK)
            state = auth_res.data["state"]

            # Forged state fails with 403
            bad_cb = self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/callback/",
                {"code": "abc", "state": "forged-state"},
                format="json",
            )
            self.assertEqual(bad_cb.status_code, status.HTTP_403_FORBIDDEN)

            with patch(
                "integrations.views.exchange_code_for_token",
                return_value={"access_token": "gho_live_mock", "scope": "read:user public_repo"},
            ), patch(
                "integrations.views.fetch_github_user",
                return_value={"id": 999, "login": "aarav-gh", "avatar_url": ""},
            ), patch(
                "integrations.views.fetch_repo_commit_signals",
                return_value={
                    "repo_full_name": "aarav-gh/django-ledger",
                    "repo_url": "https://github.com/aarav-gh/django-ledger",
                    "default_branch": "main",
                    "primary_language": "Python",
                    "stars_count": 5,
                    "commit_count": 12,
                    "author_commit_count": 10,
                    "recent_commits_summary": [],
                    "detected_signals": ["Python", "Django"],
                    "advisory_notes": "Advisory commit check.",
                },
            ):
                ok_cb = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/callback/",
                    {"code": "valid-code", "state": state},
                    format="json",
                )
                self.assertEqual(ok_cb.status_code, status.HTTP_200_OK)
                self.assertNotIn("gho_live_mock", str(ok_cb.data))

                # Replaying the exact same OAuth state must fail with 403
                replay_cb = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/callback/",
                    {"code": "valid-code", "state": state},
                    format="json",
                )
                self.assertEqual(replay_cb.status_code, status.HTTP_403_FORBIDDEN)

                link_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/repos/link/",
                    {"repo_full_name": "aarav-gh/django-ledger", "create_evidence": True},
                    format="json",
                )
                self.assertEqual(link_res.status_code, status.HTTP_201_CREATED)
                sync_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/repos/{link_res.data['id']}/sync/"
                )
                self.assertEqual(sync_res.status_code, status.HTTP_200_OK)
                self.assertTrue(sync_res.data["queued"])

            disc = self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/integrations/github/disconnect/"
            )
            self.assertEqual(disc.status_code, status.HTTP_200_OK)
            with db_tenant_context(self.inst.id):
                conn = GitHubConnection.objects.get(institution=self.inst, student=self.student)
                self.assertFalse(conn.is_active)
                self.assertEqual(conn.token_encrypted, "")
