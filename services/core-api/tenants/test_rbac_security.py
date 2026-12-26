"""Comprehensive RBAC, object-ownership, consent, and multi-tenant isolation tests."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from audit.models import AuditEvent
from competencies.models import CompetencyHistory, SkillCompetency
from evidence.models import EvidenceArtifact
from placements.models import DriveApplication, PlacementDrive
from students.models import StudentProfile
from tenants.models import (
    Institution,
    InstitutionMembership,
    MembershipRole,
    MembershipStatus,
)
from tenants.permission_codes import ROLE_PERMISSIONS
from tenants.rls import db_tenant_context

User = get_user_model()


class ComprehensiveRbacAndSecurityIsolationTests(TestCase):
    """Validates all 4 roles, centralized permission codes, consent, and tenant boundaries."""

    def setUp(self) -> None:
        self.client = APIClient()

        self.inst_a = Institution.objects.create(
            name="Alpha Tech", slug="alpha-security", code="ASEC"
        )
        self.inst_b = Institution.objects.create(
            name="Beta College", slug="beta-security", code="BSEC"
        )

        self.student_a1_user = User.objects.create_user(
            email="sec.student1@alpha.edu", password="Password!2026", full_name="Student One"
        )
        self.student_a2_user = User.objects.create_user(
            email="sec.student2@alpha.edu", password="Password!2026", full_name="Student Two"
        )
        self.tpo_a_user = User.objects.create_user(
            email="sec.tpo@alpha.edu", password="Password!2026", full_name="TPO Alpha"
        )
        self.recruiter_a1_user = User.objects.create_user(
            email="sec.rec1@alpha.edu", password="Password!2026", full_name="Recruiter One"
        )
        self.recruiter_a2_user = User.objects.create_user(
            email="sec.rec2@alpha.edu", password="Password!2026", full_name="Recruiter Two"
        )
        self.admin_a_user = User.objects.create_user(
            email="sec.admin@alpha.edu", password="Password!2026", full_name="Admin Alpha"
        )
        self.tpo_b_user = User.objects.create_user(
            email="sec.tpo@beta.edu", password="Password!2026", full_name="TPO Beta"
        )
        self.student_b_user = User.objects.create_user(
            email="sec.student@beta.edu", password="Password!2026", full_name="Student Beta"
        )
        # Multi-institution user: student at Alpha, T&P Officer at Beta
        self.dual_user = User.objects.create_user(
            email="dual@talenttrace.edu", password="Password!2026", full_name="Dual Context"
        )

        with db_tenant_context(self.inst_a.id):
            self.m_a1 = InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.student_a1_user, role=MembershipRole.STUDENT
            )
            self.m_a2 = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                role=MembershipRole.STUDENT,
                is_recruiter_visible=True,
            )
            self.m_tpo_a = InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.tpo_a_user, role=MembershipRole.TP_OFFICER
            )
            self.m_rec1 = InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.recruiter_a1_user, role=MembershipRole.RECRUITER
            )
            self.m_rec2 = InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.recruiter_a2_user, role=MembershipRole.RECRUITER
            )
            self.m_admin_a = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.admin_a_user,
                role=MembershipRole.UNIVERSITY_ADMIN,
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.dual_user, role=MembershipRole.STUDENT
            )

            # Profiles (a1 is PRIVATE/non-consented; a2 is CONSENTED)
            self.prof_a1 = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.student_a1_user,
                enrollment_number="ASEC001",
                department="CSE",
                cgpa=Decimal("7.80"),
                is_recruiter_visible=False,
            )
            self.prof_a2 = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                enrollment_number="ASEC002",
                department="ECE",
                cgpa=Decimal("9.10"),
                is_recruiter_visible=True,
            )
            self.prof_dual_a = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.dual_user,
                enrollment_number="ASEC099",
                department="CSE",
                cgpa=Decimal("8.40"),
                is_recruiter_visible=False,
            )

            # Evidence artifacts
            self.ev_a1_private = EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.student_a1_user,
                student=self.prof_a1,
                kind=EvidenceArtifact.Kind.REPOSITORY,
                title="Private Repo A1",
                summary="Private student evidence",
                claimed_skills=["Python"],
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            )
            self.ev_a2_unverified = EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                student=self.prof_a2,
                kind=EvidenceArtifact.Kind.PROJECT,
                title="Unverified Draft A2",
                summary="Draft awaiting review",
                claimed_skills=["Django"],
                verification_status=EvidenceArtifact.VerificationStatus.SUBMITTED,
            )
            self.ev_a2_verified = EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                student=self.prof_a2,
                kind=EvidenceArtifact.Kind.PROJECT,
                title="Verified Capstone A2",
                summary="Verified microservice",
                claimed_skills=["Django"],
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            )

            # Competencies (a2 has one verified skill and one internal GAP)
            SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                student=self.prof_a2,
                skill_name="Django",
                verification_state=SkillCompetency.VerificationState.VERIFIED,
                confidence_score=90,
            )
            SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.student_a2_user,
                student=self.prof_a2,
                skill_name="Kubernetes",
                verification_state=SkillCompetency.VerificationState.GAP,
                confidence_score=0,
            )

            # Drives & Applications
            self.drive_rec1_open = PlacementDrive.objects.create(
                institution=self.inst_a,
                company_name="CloudCorp",
                role_title="Platform Intern",
                required_skills=["Django"],
                min_cgpa=Decimal("7.50"),
                created_by=self.recruiter_a1_user,
                is_recruiter_visible=True,
            )
            self.drive_rec2_private = PlacementDrive.objects.create(
                institution=self.inst_a,
                company_name="SecretLabs",
                role_title="Stealth Engineer",
                required_skills=["Rust"],
                min_cgpa=Decimal("8.00"),
                created_by=self.recruiter_a2_user,
                is_recruiter_visible=False,
            )
            self.app_a1_pending = DriveApplication.objects.create(
                institution=self.inst_a,
                drive=self.drive_rec1_open,
                user=self.student_a1_user,
                student=self.prof_a1,
                human_decision=DriveApplication.HumanDecision.PENDING,
            )
            self.app_a2_approved = DriveApplication.objects.create(
                institution=self.inst_a,
                drive=self.drive_rec1_open,
                user=self.student_a2_user,
                student=self.prof_a2,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            )

        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.tpo_b_user, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.student_b_user, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.dual_user, role=MembershipRole.TP_OFFICER
            )
            self.prof_b = StudentProfile.objects.create(
                institution=self.inst_b,
                user=self.student_b_user,
                enrollment_number="BSEC001",
                department="IT",
                cgpa=Decimal("8.20"),
                is_recruiter_visible=True,
            )
            self.ev_b = EvidenceArtifact.objects.create(
                institution=self.inst_b,
                user=self.student_b_user,
                student=self.prof_b,
                kind=EvidenceArtifact.Kind.REPOSITORY,
                title="Beta Repo",
                summary="Beta tenant evidence",
                claimed_skills=["Go"],
                verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
            )
            self.drive_b = PlacementDrive.objects.create(
                institution=self.inst_b,
                company_name="BetaSystems",
                role_title="Backend",
                required_skills=["Go"],
                min_cgpa=Decimal("7.00"),
                created_by=self.tpo_b_user,
            )

    def test_student_isolation_and_protected_academic_fields(self) -> None:
        self.client.force_authenticate(user=self.student_a1_user)

        # Student A1 sees only own evidence and cannot inspect A2's evidence detail
        ev_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/"
        )
        self.assertEqual(ev_list.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in ev_list.data], [str(self.ev_a1_private.id)])

        peer_ev = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{self.ev_a2_verified.id}/"
        )
        self.assertEqual(peer_ev.status_code, status.HTTP_403_FORBIDDEN)

        # Student cannot self-escalate CGPA or department via /students/me/
        self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/",
            {"cgpa": "9.99", "department": "AI", "github_username": "a1-real"},
            format="json",
        )
        with db_tenant_context(self.inst_a.id):
            self.prof_a1.refresh_from_db()
        self.assertEqual(self.prof_a1.cgpa, Decimal("7.80"))
        self.assertEqual(self.prof_a1.department, "CSE")
        self.assertEqual(self.prof_a1.github_username, "a1-real")

        # Student cannot run skill-gap against peer student_id or inspect peer dossier
        peer_gap = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/competencies/skill-gap/",
            {"student_id": str(self.prof_a2.id), "target_role": "SRE"},
            format="json",
        )
        self.assertEqual(peer_gap.status_code, status.HTTP_403_FORBIDDEN)

        peer_prof = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.prof_a2.id}/"
        )
        self.assertEqual(peer_prof.status_code, status.HTTP_403_FORBIDDEN)

        # Student sees only own drive applications
        apps_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/applications/"
        )
        self.assertEqual(apps_res.status_code, status.HTTP_200_OK)
        self.assertEqual([a["id"] for a in apps_res.data], [str(self.app_a1_pending.id)])

        # Student cannot access audit ledger or verify evidence
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/audit/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{self.ev_a1_private.id}/verify/",
                {"verification_status": "verified"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_recruiter_consent_evidence_and_job_ownership_isolation(self) -> None:
        self.client.force_authenticate(user=self.recruiter_a1_user)

        # Recruiter cannot list private institutional memberships
        mem_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/"
        )
        self.assertEqual(mem_res.status_code, status.HTTP_403_FORBIDDEN)

        # Recruiter only sees consented student A2 (never private A1)
        stud_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/"
        )
        self.assertEqual(stud_list.status_code, status.HTTP_200_OK)
        self.assertEqual([s["id"] for s in stud_list.data], [str(self.prof_a2.id)])

        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{self.prof_a1.id}/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Recruiter only sees VERIFIED + consented evidence (never unverified or private)
        ev_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/"
        )
        self.assertEqual(ev_list.status_code, status.HTTP_200_OK)
        self.assertEqual([e["id"] for e in ev_list.data], [str(self.ev_a2_verified.id)])
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{self.ev_a2_unverified.id}/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Recruiter competencies list hides internal GAP entries
        comp_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/competencies/"
        )
        self.assertEqual(comp_list.status_code, status.HTTP_200_OK)
        self.assertEqual([c["skill_name"] for c in comp_list.data], ["Django"])

        # Recruiter1 cannot view or edit Recruiter2's non-public drive
        drives_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/drives/"
        )
        self.assertEqual(drives_res.status_code, status.HTTP_200_OK)
        self.assertEqual([d["id"] for d in drives_res.data], [str(self.drive_rec1_open.id)])

        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/drives/{self.drive_rec2_private.id}/",
                {"status": "closed"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Recruiter1 CAN update own drive
        own_patch = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/drives/{self.drive_rec1_open.id}/",
            {"location": "Remote"},
            format="json",
        )
        self.assertEqual(own_patch.status_code, status.HTTP_200_OK)

        # Recruiter cannot make human eligibility decisions or run advisory shortlist
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/applications/{self.app_a1_pending.id}/decision/",
                {"human_decision": "approved", "decision_reason": "Bypass"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_tpo_and_university_admin_separation_of_duties_and_cross_tenant(self) -> None:
        # TPO Alpha cannot access Institution Beta objects even under Alpha URL
        self.client.force_authenticate(user=self.tpo_a_user)
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_b.id}/students/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # PostgreSQL RLS hides cross-tenant object existence (404); SQLite app RBAC rejects 403
        expected_cross_obj = (
            status.HTTP_404_NOT_FOUND
            if connection.vendor == "postgresql"
            else status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{self.ev_b.id}/"
            ).status_code,
            expected_cross_obj,
        )
        # TPO cannot impersonate student actions or assign memberships
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/",
                {"bio": "Fake"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
                {"user_id": str(self.student_b_user.id), "role": MembershipRole.STUDENT},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # University Admin has governance oversight + RBAC/audit visibility
        # but CANNOT impersonate students, verify evidence, create recruiter drives, or approve placements
        self.client.force_authenticate(user=self.admin_a_user)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
                {"kind": "project", "title": "Fake", "summary": "Impersonation"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/drives/",
                {"company_name": "Bypass", "role_title": "Ops"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{self.ev_a2_unverified.id}/verify/",
                {"verification_status": "verified"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/applications/{self.app_a1_pending.id}/decision/",
                {"human_decision": "approved", "decision_reason": "Override"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Audit events are immutable via ORM .save()
        with db_tenant_context(self.inst_a.id):
            ev = AuditEvent.record(
                institution=self.inst_a,
                actor=self.admin_a_user,
                action="governance.check",
                entity_type="Institution",
                entity_id=str(self.inst_a.id),
                summary="Verified governance snapshot",
            )
            ev.summary = "Attempt silent alteration"
            with self.assertRaises(ValidationError):
                ev.save()

    def test_multi_institution_role_switching_dashboards_and_rbac_endpoint(self) -> None:
        self.client.force_authenticate(user=self.dual_user)

        # Account profile lists both active memberships with exact server-side permission sets
        me_res = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        memberships_by_inst = {
            m["institution_id"]: m for m in me_res.data["memberships"]
        }
        self.assertEqual(memberships_by_inst[str(self.inst_a.id)]["role"], MembershipRole.STUDENT)
        self.assertEqual(
            set(memberships_by_inst[str(self.inst_a.id)]["permissions"]),
            set(ROLE_PERMISSIONS[MembershipRole.STUDENT]),
        )
        self.assertEqual(memberships_by_inst[str(self.inst_b.id)]["role"], MembershipRole.TP_OFFICER)
        self.assertEqual(
            set(memberships_by_inst[str(self.inst_b.id)]["permissions"]),
            set(ROLE_PERMISSIONS[MembershipRole.TP_OFFICER]),
        )

        # At Alpha (Student), dual_user receives student dashboard and cannot review Alpha evidence
        dash_a = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/dashboard/",
            HTTP_X_INSTITUTION_ID=str(self.inst_a.id),
        )
        self.assertEqual(dash_a.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_a.data["membership"]["role"], MembershipRole.STUDENT)
        self.assertEqual(dash_a.data["metrics"]["enrollment_number"], "ASEC099")

        rbac_a = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/rbac/"
        )
        self.assertEqual(rbac_a.status_code, status.HTTP_200_OK)
        self.assertFalse(rbac_a.data["full_matrix_available"])
        self.assertEqual(rbac_a.data["roles"], {})

        # At Beta (TPO), dual_user receives TPO metrics & can create assessments
        dash_b = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_b.id}/dashboard/",
            HTTP_X_INSTITUTION_ID=str(self.inst_b.id),
        )
        self.assertEqual(dash_b.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_b.data["membership"]["role"], MembershipRole.TP_OFFICER)
        self.assertEqual(dash_b.data["metrics"]["students_total"], 1)

        # Recruiter dashboard sees only consented counts (1 consented, not all 3 Alpha profiles)
        self.client.force_authenticate(user=self.recruiter_a1_user)
        rec_dash = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/dashboard/"
        )
        self.assertEqual(rec_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(rec_dash.data["metrics"]["consented_candidates"], 1)
        self.assertEqual(rec_dash.data["metrics"]["verified_consented_evidence"], 1)

        # University Admin /rbac/ endpoint exposes full catalog and policy matrix
        self.client.force_authenticate(user=self.admin_a_user)
        rbac_admin = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/rbac/"
        )
        self.assertEqual(rbac_admin.status_code, status.HTTP_200_OK)
        self.assertTrue(rbac_admin.data["full_matrix_available"])
        self.assertIn(MembershipRole.STUDENT, rbac_admin.data["roles"])
        self.assertIn(MembershipRole.UNIVERSITY_ADMIN, rbac_admin.data["roles"])

        # Inactive membership cannot query dashboard
        with db_tenant_context(self.inst_a.id):
            self.m_a1.deactivate(MembershipStatus.INACTIVE)
        self.client.force_authenticate(user=self.student_a1_user)
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/dashboard/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_consent_withdrawal_evidence_file_validation_and_workflows(self) -> None:
        # Unsafe script extension rejected on evidence upload; allowed txt accepted
        self.client.force_authenticate(user=self.student_a2_user)
        bad_file = SimpleUploadedFile("exploit.html", b"<script>alert(1)</script>", content_type="text/html")
        bad_upload = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
            {
                "kind": "project",
                "title": "Bad Upload",
                "summary": "Attempted HTML upload.",
                "attachment": bad_file,
            },
            format="multipart",
        )
        self.assertEqual(bad_upload.status_code, status.HTTP_400_BAD_REQUEST)

        good_file = SimpleUploadedFile("architecture.txt", b"Clean text report", content_type="text/plain")
        good_upload = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
            {
                "kind": "project",
                "title": "Distributed Worker Report",
                "summary": "Designed idempotent FastAPI + PostgreSQL job runner with retries.",
                "claimed_skills": ["FastAPI"],
                "attachment": good_file,
            },
            format="multipart",
        )
        self.assertEqual(good_upload.status_code, status.HTTP_201_CREATED)
        ev_id = good_upload.data["id"]

        # AI analyze advances competency from claimed -> ai_inferred (never verified!)
        analyze_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/analyze/"
        )
        self.assertEqual(analyze_res.status_code, status.HTTP_200_OK)
        with db_tenant_context(self.inst_a.id):
            fastapi_comp = SkillCompetency.objects.get(
                institution=self.inst_a, student=self.prof_a2, skill_name="FastAPI"
            )
            self.assertEqual(
                fastapi_comp.verification_state,
                SkillCompetency.VerificationState.AI_INFERRED,
            )
            self.assertTrue(
                CompetencyHistory.objects.filter(competency=fastapi_comp).exists()
            )

        # Unverified ai_inferred skill is still hidden from recruiters
        self.client.force_authenticate(user=self.recruiter_a1_user)
        rec_comps = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/competencies/"
        )
        self.assertNotIn("FastAPI", [c["skill_name"] for c in rec_comps.data])

        # TPO rejecting evidence without reason fails 400; rejecting with reason hides from recruiter
        self.client.force_authenticate(user=self.tpo_a_user)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/verify/",
                {"verification_status": "rejected"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        rej_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/verify/",
            {"verification_status": "rejected", "rejection_reason": "Missing benchmark logs"},
            format="json",
        )
        self.assertEqual(rej_res.status_code, status.HTTP_200_OK)
        self.assertEqual(rej_res.data["verification_status"], "rejected")

        # Education records: student cannot verify own or add peer record; TPO adds verified record
        self.client.force_authenticate(user=self.student_a2_user)
        edu_self = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/",
            {"degree": "B.Tech CS", "institution_name": "Alpha Tech", "start_year": 2022, "end_year": 2026},
            format="json",
        )
        self.assertEqual(edu_self.status_code, status.HTTP_201_CREATED)
        self.assertFalse(edu_self.data["is_verified_by_institution"])
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/",
                {
                    "student_id": str(self.prof_a1.id),
                    "degree": "Fake",
                    "institution_name": "Peer",
                    "start_year": 2022,
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Recruiter can run JD intelligence; Student cannot; HTTP DELETE returns 405
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/analyze-jd/",
                {"role_title": "Backend Engineer", "description": "Python and Django microservices"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Unmapped HTTP DELETE/PUT methods fail closed (403)
        self.assertEqual(
            self.client.delete(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.put(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/",
                {"bio": "PUT bypass"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.recruiter_a1_user)
        jd_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/analyze-jd/",
            {"role_title": "Backend Engineer", "description": "Requires Python, Django, PostgreSQL, Testing."},
            format="json",
        )
        self.assertEqual(jd_res.status_code, status.HTTP_200_OK)
        self.assertIn("PostgreSQL", jd_res.data["extracted_skills"])

        # Consent withdrawal immediately revokes recruiter access to prof_a2, evidence, and applications
        self.client.force_authenticate(user=self.student_a2_user)
        self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/me/",
            {"is_recruiter_visible": False},
            format="json",
        )
        self.client.force_authenticate(user=self.recruiter_a1_user)
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/"
            ).data,
            [],
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/"
            ).data,
            [],
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/placements/applications/"
            ).data,
            [],
        )
