"""Automated tests for TalentTrace Achievement Badges (22 Core + 91 Expanded), RBAC, and integrity rules."""

from __future__ import annotations

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from assessments.models import AssessmentAttempt, PracticalAssessment
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from placements.models import DriveApplication, PlacementDrive
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context

from .catalog import CORE_22_SPECS, EXPANDED_91_SPECS
from .engine import ensure_badge_catalog, evaluate_badges_for_student
from .models import BadgeDefinition, StudentBadgeAward


class BadgeSystemTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.inst = Institution.objects.create(name="Quasar Tech", slug="quasar-b", code="QTB")
        self.other_inst = Institution.objects.create(name="Zenith Tech", slug="zenith-b", code="ZTB")
        with db_tenant_context(self.inst.id):
            self.stu_user = User.objects.create_user(email="b_stu@q.edu", password="Pass!123", full_name="Stu One")
            self.peer_user = User.objects.create_user(email="b_peer@q.edu", password="Pass!123", full_name="Private Peer")
            self.tpo_user = User.objects.create_user(email="b_tpo@q.edu", password="Pass!123", full_name="TPO")
            self.rec_user = User.objects.create_user(email="b_rec@q.edu", password="Pass!123", full_name="Recruiter")
            self.adm_user = User.objects.create_user(email="b_adm@q.edu", password="Pass!123", full_name="Admin")

            InstitutionMembership.objects.create(institution=self.inst, user=self.stu_user, role=MembershipRole.STUDENT, is_active=True)
            InstitutionMembership.objects.create(institution=self.inst, user=self.peer_user, role=MembershipRole.STUDENT, is_active=True)
            InstitutionMembership.objects.create(institution=self.inst, user=self.tpo_user, role=MembershipRole.TP_OFFICER, is_active=True)
            InstitutionMembership.objects.create(institution=self.inst, user=self.rec_user, role=MembershipRole.RECRUITER, is_active=True)
            InstitutionMembership.objects.create(institution=self.inst, user=self.adm_user, role=MembershipRole.UNIVERSITY_ADMIN, is_active=True)

            self.stu = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu_user,
                enrollment_number="QB01",
                department="CS",
                cgpa=9.0,
                github_username="stu-one",
                portfolio_url="https://stuone.dev",
                is_recruiter_visible=True,
            )
            self.peer = StudentProfile.objects.create(
                institution=self.inst,
                user=self.peer_user,
                enrollment_number="QB02",
                department="CS",
                cgpa=8.5,
                is_recruiter_visible=False,
            )

    def test_catalog_contains_exact_22_core_and_91_expanded_unique_slugs(self) -> None:
        self.assertEqual(len(CORE_22_SPECS), 22)
        self.assertEqual(len(EXPANDED_91_SPECS), 91)
        all_specs = CORE_22_SPECS + EXPANDED_91_SPECS
        self.assertEqual(len({s.slug for s in all_specs}), 113)
        with db_tenant_context(self.inst.id):
            ensure_badge_catalog(self.inst)
            self.assertEqual(BadgeDefinition.objects.filter(institution=self.inst).count(), 113)
            self.assertEqual(BadgeDefinition.objects.filter(institution=self.inst, is_core_22=True).count(), 22)

    def test_claimed_and_ai_inferred_skills_never_unlock_badges(self) -> None:
        with db_tenant_context(self.inst.id):
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                skill_name="Python",
                verification_state=SkillCompetency.VerificationState.CLAIMED,
            )
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                skill_name="PostgreSQL",
                verification_state=SkillCompetency.VerificationState.AI_INFERRED,
                ai_confidence_score=95,
                confidence_score=95,
            )
            awarded = evaluate_badges_for_student(institution=self.inst, student=self.stu)
            self.assertEqual(awarded, [])

    def test_verified_records_unlock_badges_without_duplicates_and_enforce_rbac(self) -> None:
        with db_tenant_context(self.inst.id):
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                skill_name="Python",
                category="Programming",
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                confidence_score=92,
                verified_by=self.tpo_user,
            )
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                skill_name="Django",
                category="Backend",
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                confidence_score=90,
                verified_by=self.tpo_user,
            )
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                skill_name="PostgreSQL",
                category="Database",
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                confidence_score=89,
                verified_by=self.tpo_user,
            )
            EvidenceArtifact.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.stu,
                kind=EvidenceArtifact.Kind.REPOSITORY,
                title="Verified Ledger API",
                summary="Multi-tenant repo",
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
                verified_by=self.tpo_user,
            )
            ass_py = PracticalAssessment.objects.create(
                institution=self.inst,
                title="Python Practical",
                target_skill="Python",
                prompt_spec="Solve",
                created_by=self.tpo_user,
            )
            AssessmentAttempt.objects.create(
                institution=self.inst,
                assessment=ass_py,
                user=self.stu_user,
                student=self.stu,
                score=91,
                status=AssessmentAttempt.Status.PASSED,
                integrity_status="clean",
            )
            first = evaluate_badges_for_student(institution=self.inst, student=self.stu, actor=self.tpo_user)
            slugs = {a.badge.slug for a in first}
            self.assertIn("python-expert", slugs)
            self.assertIn("postgresql-pro", slugs)
            self.assertIn("assessment-passed", slugs)
            self.assertIn("verified-talent", slugs)
            self.assertIn("github-verified", slugs)
            self.assertIn("portfolio-verified", slugs)
            self.assertIn("top-performer", slugs)

            # Duplicate evaluation never duplicates existing awards
            second = evaluate_badges_for_student(institution=self.inst, student=self.stu, actor=self.tpo_user)
            self.assertEqual(second, [])

            # Give peer a verified badge while peer is NOT recruiter visible
            SkillCompetency.objects.create(
                institution=self.inst,
                user=self.peer_user,
                student=self.peer,
                skill_name="PostgreSQL",
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                verified_by=self.tpo_user,
            )
            evaluate_badges_for_student(institution=self.inst, student=self.peer, actor=self.tpo_user)

        # Student cannot self-evaluate or revoke or inspect peer
        self.client.force_authenticate(user=self.stu_user)
        self.assertEqual(
            self.client.post(f"/api/v1/tenants/institutions/{self.inst.id}/badges/evaluate/", {}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/?student_id={self.peer.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        own_res = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/")
        self.assertEqual(own_res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(own_res.data["earned"]), 5)
        code = own_res.data["earned"][0]["verification_code"]

        # Shareable public verification check succeeds for earned badge
        self.client.force_authenticate(user=None)
        ver_res = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/verify/{code}/")
        self.assertEqual(ver_res.status_code, status.HTTP_200_OK)
        self.assertTrue(ver_res.data["verified"])

        # Recruiter sees consented stu badges only, NOT non-consented peer
        self.client.force_authenticate(user=self.rec_user)
        rec_res = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/")
        self.assertEqual(rec_res.status_code, status.HTTP_200_OK)
        rec_student_ids = {item["student_id"] for item in rec_res.data["earned"]}
        self.assertIn(str(self.stu.id), rec_student_ids)
        self.assertNotIn(str(self.peer.id), rec_student_ids)
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/?student_id={self.peer.id}").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Even if peer enables consent while SUSPENDED, Recruiter must NOT see their badges
        with db_tenant_context(self.inst.id):
            self.peer.is_recruiter_visible = True
            self.peer.status = StudentProfile.Status.SUSPENDED
            self.peer.save(update_fields=["is_recruiter_visible", "status"])
        rec_res2 = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/")
        self.assertNotIn(str(self.peer.id), {item["student_id"] for item in rec_res2.data["earned"]})
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/?student_id={self.peer.id}").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Admin revokes an award -> excluded from earned & fails verification code
        self.client.force_authenticate(user=self.adm_user)
        aw_id = own_res.data["earned"][0]["id"]
        rev_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/badges/awards/{aw_id}/revoke/",
            {"reason": "Manual audit revocation check"},
            format="json",
        )
        self.assertEqual(rev_res.status_code, status.HTTP_200_OK)
        self.assertEqual(rev_res.data["status"], "revoked")
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/verify/{code}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
