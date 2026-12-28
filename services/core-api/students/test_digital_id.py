"""Comprehensive backend tests for Student Digital Identity Card, QR Verification, Photos, Privacy & RLS."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from assessments.models import AssessmentAttempt, PracticalAssessment
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from students.models import Department, EducationRecord, StudentDigitalCredential, StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole, MembershipStatus
from tenants.rls import db_tenant_context

User = get_user_model()

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?"
    b"\x00\x05\xfe\x02\xfeA\x89\x97\x85\x00\x00\x00\x00IEND\xaeB`\x82"
)
VALID_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xd9"


class StudentDigitalIdentityCardTests(TestCase):
    """Covers Digital ID Card aggregation, RBAC, privacy controls, public QR verification & RLS."""

    def setUp(self) -> None:
        self.inst_a = Institution.objects.create(
            name="Digital ID Alpha Institute",
            slug="dig-alpha",
            code="DIGA",
        )
        self.inst_b = Institution.objects.create(
            name="Digital ID Beta College",
            slug="dig-beta",
            code="DIGB",
        )

        self.student_a_user = User.objects.create_user(
            email="student.a@diga.edu",
            password="Password!2026",
            full_name="Aarav Deshmukh",
            headline="Systems & Backend Engineer",
        )
        self.student_a2_user = User.objects.create_user(
            email="student.a2@diga.edu",
            password="Password!2026",
            full_name="Rohan Kulkarni",
        )
        self.tpo_a_user = User.objects.create_user(
            email="tpo.a@diga.edu",
            password="Password!2026",
            full_name="TPO Alpha",
        )
        self.student_b_user = User.objects.create_user(
            email="student.b@digb.edu",
            password="Password!2026",
            full_name="Priya Nair",
        )

        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                user=self.student_a_user,
                institution=self.inst_a,
                role=MembershipRole.STUDENT,
                status=MembershipStatus.ACTIVE,
            )
            InstitutionMembership.objects.create(
                user=self.student_a2_user,
                institution=self.inst_a,
                role=MembershipRole.STUDENT,
                status=MembershipStatus.ACTIVE,
            )
            InstitutionMembership.objects.create(
                user=self.tpo_a_user,
                institution=self.inst_a,
                role=MembershipRole.TP_OFFICER,
                status=MembershipStatus.ACTIVE,
            )
            self.dept_a = Department.objects.create(
                institution=self.inst_a,
                code="CSE",
                name="Computer Science & Engineering",
            )
            self.profile_a = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                department_ref=self.dept_a,
                enrollment_number="TT-2026-004821",
                graduation_year=2026,
                cgpa=Decimal("8.92"),
                github_username="aarav-builds",
                linkedin_url="https://linkedin.com/in/aarav-builds",
                portfolio_url="https://aarav.dev",
                identity_verified=True,
                identity_verified_at=timezone.now(),
                identity_verified_by=self.tpo_a_user,
                is_recruiter_visible=True,
            )
            self.profile_a2 = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                department_ref=self.dept_a,
                enrollment_number="TT-2026-004899",
                graduation_year=2026,
                cgpa=Decimal("8.10"),
                identity_verified=False,
            )
            EducationRecord.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                degree="B.Tech",
                institution_name=self.inst_a.name,
                field_of_study="Computer Science",
                start_year=2022,
                end_year=2026,
                grade="8.92 CGPA",
                is_verified_by_institution=True,
            )
            # One human-verified competency + one pending/claimed skill
            SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                skill_name="Python",
                category="Backend",
                claimed_level=SkillCompetency.Proficiency.ADVANCED,
                verified_level=SkillCompetency.Proficiency.ADVANCED,
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                ai_confidence_score=0.92,
                verified_by=self.tpo_a_user,
                verified_at=timezone.now(),
            )
            SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                skill_name="Rust",
                category="Systems",
                claimed_level=SkillCompetency.Proficiency.BEGINNER,
                verification_state=SkillCompetency.VerificationState.CLAIMED,
                ai_confidence_score=0.40,
            )
            EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                kind=EvidenceArtifact.Kind.PROJECT,
                title="Distributed KV Store",
                summary="Raft implementation",
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
                verified_by=self.tpo_a_user,
                verified_at=timezone.now(),
            )
            EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                kind=EvidenceArtifact.Kind.CERTIFICATE,
                title="AWS Solutions Architect",
                summary="Verified cert",
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
                verified_by=self.tpo_a_user,
                verified_at=timezone.now(),
            )

        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                user=self.student_b_user,
                institution=self.inst_b,
                role=MembershipRole.STUDENT,
                status=MembershipStatus.ACTIVE,
            )
            self.dept_b = Department.objects.create(
                institution=self.inst_b,
                code="ECE",
                name="Electronics",
            )
            self.profile_b = StudentProfile.objects.create(
                institution=self.inst_b,
                user=self.student_b_user,
                department_ref=self.dept_b,
                enrollment_number="DIGB-2026-001",
                graduation_year=2026,
                cgpa=Decimal("9.10"),
            )

        self.client_a = APIClient()
        self.client_a.force_authenticate(user=self.student_a_user)

        self.client_a2 = APIClient()
        self.client_a2.force_authenticate(user=self.student_a2_user)

        self.client_tpo_a = APIClient()
        self.client_tpo_a.force_authenticate(user=self.tpo_a_user)

        self.client_b = APIClient()
        self.client_b.force_authenticate(user=self.student_b_user)

    def test_student_digital_id_readiness_pending_when_no_graded_attempts_and_real_when_graded(self) -> None:
        # Pending UNGRADED submitted attempt must NOT produce fake 0% or fake 84%
        with db_tenant_context(self.inst_a.id):
            assessment = PracticalAssessment.objects.create(
                institution=self.inst_a,
                title="Python Backend Lab",
                target_skill="Python",
                prompt_spec="Implement health check",
                created_by=self.tpo_a_user,
            )
            AssessmentAttempt.objects.create(
                institution=self.inst_a,
                user=self.student_a_user,
                student=self.profile_a,
                assessment=assessment,
                submitted_code="def health(): return True",
                score=0,
                status=AssessmentAttempt.Status.SUBMITTED,
            )

        resp = self.client_a.get("/api/v1/student/digital-id/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["student_name"], "Aarav Deshmukh")
        self.assertEqual(data["student_id"], "TT-2026-004821")
        self.assertEqual(data["course"], "B.Tech — Computer Science")
        self.assertEqual(data["batch"], "2022 – 2026")
        self.assertTrue(data["identity_verified"])
        self.assertEqual(data["credential_status"], "verified")

        # Only human_verified skill appears in verified_competencies! Claimed "Rust" must be separated.
        verified_names = [item["skill_name"] for item in data["verified_competencies"]]
        self.assertEqual(verified_names, ["Python"])
        unverified_names = [item["skill_name"] for item in data["unverified_competencies"]]
        self.assertEqual(unverified_names, ["Rust"])

        # Readiness MUST be null / assessment_pending (no fake 84 or 0!)
        self.assertIsNone(data["readiness"]["score"])
        self.assertEqual(data["readiness"]["status"], "assessment_pending")
        self.assertEqual(data["readiness"]["label"], "Assessment Pending")

        # Now grade the attempt (passed = 90) -> score must become a real integer 0..100
        with db_tenant_context(self.inst_a.id):
            attempt = AssessmentAttempt.objects.get(student=self.profile_a)
            attempt.status = AssessmentAttempt.Status.PASSED
            attempt.score = 90
            attempt.save(update_fields=["status", "score", "updated_at"])

        resp2 = self.client_a.get("/api/v1/student/digital-id/")
        self.assertEqual(resp2.status_code, status.HTTP_200_OK)
        data2 = resp2.json()
        self.assertIsNotNone(data2["readiness"]["score"])
        self.assertGreater(data2["readiness"]["score"], 0)
        self.assertEqual(data2["readiness"]["status"], "scored")

    def test_public_qr_verification_endpoint_privacy_revocation_expiry_and_404(self) -> None:
        owner_resp = self.client_a.get("/api/v1/student/digital-id/")
        self.assertEqual(owner_resp.status_code, status.HTTP_200_OK)
        token = owner_resp.json()["public_token"]

        # Unauthenticated public client verifies QR
        anon = APIClient()
        pub_resp = anon.get(f"/api/v1/public/verify/student/{token}/")
        self.assertEqual(pub_resp.status_code, status.HTTP_200_OK)
        pub = pub_resp.json()
        self.assertTrue(pub["verified"])
        self.assertEqual(pub["credential_status"], "verified")
        self.assertEqual(pub["student_name"], "Aarav Deshmukh")
        # PII leak check: email/phone/raw user UUID/unverified skills absent
        self.assertNotIn("user_email", pub)
        self.assertNotIn("phone_number", pub)
        self.assertNotIn("student.a@diga.edu", str(pub))
        self.assertNotIn("Rust", str(pub))
        self.assertNotEqual(pub["student_id_masked"], "TT-2026-004821")
        self.assertIn("***", pub["student_id_masked"])

        # Privacy toggle: hide social links publicly
        patch_resp = self.client_a.patch(
            "/api/v1/student/digital-id/",
            {"show_social_links_publicly": False},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        pub_hidden = anon.get(f"/api/v1/public/verify/student/{token}/").json()
        self.assertEqual(pub_hidden["social_links"], {})
        # Owner still sees own social links
        owner_after = self.client_a.get("/api/v1/student/digital-id/").json()
        self.assertIn("github", owner_after["social_links"])

        # TPO revokes credential -> public view returns verified=False and strips details
        revoke_resp = self.client_tpo_a.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.profile_a.id}/digital-id/manage/",
            {"action": "revoke", "reason": "ID card reissued after name correction"},
            format="json",
        )
        self.assertEqual(revoke_resp.status_code, status.HTTP_200_OK)
        pub_revoked = anon.get(f"/api/v1/public/verify/student/{token}/").json()
        self.assertFalse(pub_revoked["verified"])
        self.assertEqual(pub_revoked["credential_status"], "revoked")
        self.assertEqual(pub_revoked["verified_competencies"], [])
        self.assertEqual(pub_revoked["achievements"], [])
        self.assertIsNone(pub_revoked["photo_url"])

        # Restore and then test expired
        self.client_tpo_a.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.profile_a.id}/digital-id/manage/",
            {"action": "restore"},
            format="json",
        )
        self.client_tpo_a.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.profile_a.id}/digital-id/manage/",
            {
                "action": "set_expiry",
                "expires_at": (timezone.now() - timedelta(hours=1)).isoformat(),
            },
            format="json",
        )
        pub_expired = anon.get(f"/api/v1/public/verify/student/{token}/").json()
        self.assertFalse(pub_expired["verified"])
        self.assertEqual(pub_expired["credential_status"], "expired")

        # Invalid token -> 404
        invalid_resp = anon.get("/api/v1/public/verify/student/nonexistent-token-999/")
        self.assertEqual(invalid_resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_cross_student_cross_tenant_and_privilege_escalation_blocked(self) -> None:
        # Student A cannot self-verify identity_verified via /me/
        self.client_a2.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/",
            {"identity_verified": True, "cgpa": "9.99"},
            format="json",
        )
        with db_tenant_context(self.inst_a.id):
            self.profile_a2.refresh_from_db()
            self.assertFalse(self.profile_a2.identity_verified)
            self.assertEqual(self.profile_a2.cgpa, Decimal("8.10"))

        # Student A2 cannot manage student A's credential (403)
        manage_forbidden = self.client_a2.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.profile_a.id}/digital-id/manage/",
            {"action": "verify_identity"},
            format="json",
        )
        self.assertEqual(manage_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Cross-tenant: Student B cannot access Institution A Digital ID
        cross_get = self.client_b.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/digital-id/"
        )
        self.assertIn(cross_get.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))

        cross_manage = self.client_b.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.profile_a.id}/digital-id/manage/",
            {"action": "revoke"},
            format="json",
        )
        self.assertIn(cross_manage.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))

    def test_student_photo_upload_magic_bytes_streaming_and_deletion(self) -> None:
        photo_url = f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/photo/"

        # Reject spoofed executable disguised as PNG
        spoofed = SimpleUploadedFile("avatar.png", b"MZ\x90\x00not-a-png", content_type="image/png")
        bad_resp = self.client_a.post(photo_url, {"photo": spoofed}, format="multipart")
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Upload valid PNG
        valid_png = SimpleUploadedFile("avatar.png", VALID_PNG_BYTES, content_type="image/png")
        ok_resp = self.client_a.post(photo_url, {"photo": valid_png}, format="multipart")
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK, ok_resp.content)
        self.assertTrue(ok_resp.json()["has_profile_photo"])

        # Owner can stream photo bytes with image/png
        get_resp = self.client_a.get(photo_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp["Content-Type"], "image/png")

        # Public QR photo endpoint streams when public & active, and hides when toggled off
        token = self.client_a.get("/api/v1/student/digital-id/").json()["public_token"]
        anon = APIClient()
        pub_photo = anon.get(f"/api/v1/public/verify/student/{token}/photo/")
        self.assertEqual(pub_photo.status_code, status.HTTP_200_OK)

        self.client_a.patch("/api/v1/student/digital-id/", {"show_photo_publicly": False}, format="json")
        pub_photo_hidden = anon.get(f"/api/v1/public/verify/student/{token}/photo/")
        self.assertEqual(pub_photo_hidden.status_code, status.HTTP_404_NOT_FOUND)

        # Delete photo
        del_resp = self.client_a.delete(photo_url)
        self.assertEqual(del_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(del_resp.json()["has_profile_photo"])

    def test_postgresql_rls_and_composite_fk_on_digital_credentials(self) -> None:
        # Ensure credential is created in Inst A
        resp = self.client_a.get("/api/v1/student/digital-id/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        with db_tenant_context(self.inst_b.id):
            # Tenant B ORM query must never see Tenant A's credential
            self.assertEqual(StudentDigitalCredential.objects.filter(institution=self.inst_b).count(), 0)
            if connection.vendor == "postgresql":
                self.assertEqual(StudentDigitalCredential.objects.count(), 0)
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        StudentDigitalCredential.objects.create(
                            institution=self.inst_b,
                            user=self.student_a_user,
                            student=self.profile_a,  # belongs to inst_a!
                            credential_code="TT-FORGED-9999",
                        )
