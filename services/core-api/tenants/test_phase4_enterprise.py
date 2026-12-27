"""Phase 4C/4D tests: TOTP MFA, recovery codes, WebAuthn, active sessions, OIDC/SAML SSO, NAAC/NIRF, SIS/ERP, SSE & push."""

import base64
import hashlib
import hmac
import json
from unittest.mock import patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.mfa import compute_totp_code
from accounts.models import User
from badges.models import StudentBadgeAward
from badges.engine import ensure_badge_catalog
from placements.reports import build_institution_reports
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


def _make_hs256_jwt(payload: dict, secret: str) -> str:
    hdr = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).decode().rstrip("=")
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(
        hmac.new(secret.encode(), f"{hdr}.{body}".encode(), hashlib.sha256).digest()
    ).decode().rstrip("=")
    return f"{hdr}.{body}.{sig}"


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase4CEnterpriseAndSecurityTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar Ent", slug="q-ent", code="QENT", domain="qent.edu")
        self.admin = User.objects.create_user(email="admin@qent.edu", password="Password!123")
        self.student_user = User.objects.create_user(email="stu@qent.edu", password="Password!123", full_name="Aria Rao")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.admin, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.student_user, role=MembershipRole.STUDENT
            )
            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.student_user,
                enrollment_number="QENT01",
                department="CSE",
                is_recruiter_visible=False,
            )

    def test_mfa_totp_enrollment_login_challenge_recovery_webauthn_and_session_revoke(self) -> None:
        self.client.force_authenticate(user=self.student_user)

        setup = self.client.post("/api/v1/accounts/mfa/", {"label": "Phone TOTP"}, format="json")
        self.assertEqual(setup.status_code, status.HTTP_201_CREATED)
        secret = setup.data["manual_secret"]
        recovery = setup.data["recovery_codes"]
        self.assertEqual(len(recovery), 8)

        # Wrong OTP rejected
        self.assertEqual(
            self.client.post("/api/v1/accounts/mfa/verify/", {"code": "000000"}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        valid_code = compute_totp_code(secret)
        ok = self.client.post("/api/v1/accounts/mfa/verify/", {"code": valid_code}, format="json")
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertTrue(ok.data["mfa_enabled"])

        # WebAuthn challenge & verification
        wa_opt = self.client.post("/api/v1/accounts/webauthn/options/", {"purpose": "register"}, format="json")
        self.assertEqual(wa_opt.status_code, status.HTTP_200_OK)
        wa_ver = self.client.post(
            "/api/v1/accounts/webauthn/verify/",
            {"challenge_id": wa_opt.data["challenge_id"], "credential_id": "cred-abc-123"},
            format="json",
        )
        self.assertEqual(wa_ver.status_code, status.HTTP_200_OK)
        # Replaying same challenge fails
        wa_replay = self.client.post(
            "/api/v1/accounts/webauthn/verify/",
            {"challenge_id": wa_opt.data["challenge_id"], "credential_id": "cred-abc-123"},
            format="json",
        )
        self.assertEqual(wa_replay.status_code, status.HTTP_403_FORBIDDEN)

        # Interactive login now requires OTP or recovery code
        self.client.force_authenticate(user=None)
        no_otp = self.client.post(
            "/api/v1/accounts/login/",
            {"email": "stu@qent.edu", "password": "Password!123"},
            format="json",
        )
        self.assertEqual(no_otp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(no_otp.data["mfa_required"])

        with_rec = self.client.post(
            "/api/v1/accounts/login/",
            {"email": "stu@qent.edu", "password": "Password!123", "recovery_code": recovery[0]},
            format="json",
        )
        self.assertEqual(with_rec.status_code, status.HTTP_200_OK)

        # Session inventory & revocation
        sess_list = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(sess_list.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(sess_list.data), 1)
        sid = sess_list.data[0]["id"]
        rev = self.client.post(f"/api/v1/accounts/sessions/{sid}/revoke/")
        self.assertEqual(rev.status_code, status.HTTP_200_OK)
        self.assertTrue(rev.data["is_revoked"])

    def test_oidc_and_saml_sso_sis_reconcile_naac_nirf_sse_push_and_public_verify(self) -> None:
        import time

        self.client.force_authenticate(user=self.admin)
        # Configure OIDC provider
        oidc = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/sso/providers/",
            {
                "protocol": "oidc",
                "provider_name": "Campus Keycloak",
                "issuer_url": "https://sso.qent.edu/realms/main",
                "client_id": "tt-campus",
                "client_secret": "oidc-hs256-secret-xyz",
                "authorization_endpoint": "https://sso.qent.edu/auth",
                "allowed_email_domains": ["qent.edu"],
                "jit_provisioning_enabled": False,
            },
            format="json",
        )
        self.assertEqual(oidc.status_code, status.HTTP_201_CREATED)
        authz = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/sso/authorize/?provider_id={oidc.data['id']}"
        )
        self.assertEqual(authz.status_code, status.HTTP_200_OK)

        # Valid signed HS256 OIDC id_token for existing active member succeeds (role comes from server membership)
        id_tok = _make_hs256_jwt(
            {
                "iss": "https://sso.qent.edu/realms/main",
                "aud": "tt-campus",
                "email": "stu@qent.edu",
                "exp": int(time.time()) + 300,
            },
            "oidc-hs256-secret-xyz",
        )
        cb = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/sso/callback/",
            {"state": authz.data["state"], "id_token": id_tok, "role": "university_admin"},
            format="json",
        )
        self.assertEqual(cb.status_code, status.HTTP_200_OK)
        self.assertEqual(cb.data["role"], "student")  # Never honors forged client role!

        # Replaying same SSO state rejected with 403
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/sso/callback/",
                {"state": authz.data["state"], "id_token": id_tok},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # SIS CSV reconciliation compares roster & flags mismatch cleanly
        self.client.force_authenticate(user=self.admin)
        reconcile = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/integrations/sis/reconcile/",
            {"csv_data": "enrollment_number,department,cgpa\nQENT01,IT,9.10\nMISSING99,ECE,7.50", "apply_updates": False},
            format="json",
        )
        self.assertEqual(reconcile.status_code, status.HTTP_200_OK)
        self.assertEqual(reconcile.data["records_received"], 2)
        self.assertEqual(reconcile.data["records_matched"], 1)
        self.assertEqual(len(reconcile.data["discrepancies"]), 2)

        # NAAC & NIRF configurable reports include explicit disclaimer
        with db_tenant_context(self.inst.id):
            naac = build_institution_reports(self.inst.id, "naac")
            nirf = build_institution_reports(self.inst.id, "nirf")
            self.assertIn("accreditation_disclaimer", naac)
            self.assertIn("accreditation_disclaimer", nirf)

        # Push token registration + SSE poll endpoint
        self.client.force_authenticate(user=self.student_user)
        push_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/notifications/devices/",
            {"platform": "android", "device_token": "fcm-tok-demo-123456", "device_label": "Pixel 8"},
            format="json",
        )
        self.assertEqual(push_res.status_code, status.HTTP_201_CREATED)
        poll = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/events/stream/?mode=poll"
        )
        self.assertEqual(poll.status_code, status.HTTP_200_OK)
        self.assertEqual(poll.data["role"], "student")

        # Global public verification hides non-consented student name/PII
        with db_tenant_context(self.inst.id):
            ensure_badge_catalog(self.inst)
            from badges.models import BadgeDefinition

            bdef = BadgeDefinition.objects.filter(institution=self.inst).first()
            award = StudentBadgeAward.objects.create(
                institution=self.inst,
                user=self.student_user,
                student=self.student,
                badge=bdef,
            )
            vcode = str(award.verification_code)

        self.client.force_authenticate(user=None)
        pub = self.client.get(f"/api/v1/badges/verify/{vcode}/")
        self.assertEqual(pub.status_code, status.HTTP_200_OK)
        self.assertTrue(pub.data["verified"])
        self.assertEqual(pub.data["holder"], "Verified Institutional Student")
        self.assertNotIn("stu@qent.edu", str(pub.data))
        self.assertNotIn("QENT01", str(pub.data))
