"""Phase 13 Operational Readiness, 25-Step Pilot Lifecycle, and Adversarial Product Audit Tests."""

from __future__ import annotations

from datetime import timedelta
import io
import json
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User, UserSession
from assessments.models import (
    AssessmentAssignment,
    AssessmentAttempt,
    PracticalAssessment,
    QuestionBankItem,
)
from audit.models import AuditEvent
from badges.models import StudentBadgeAward
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact, EvidenceRevision
from placements.models import (
    DriveApplication,
    InterviewRound,
    PlacementDrive,
    PlacementOffer,
)
from students.models import Department, StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase13PilotAndAdversarialAuditTests(APITestCase):
    """Validates all 25 campus pilot lifecycle stages and Section 12 enterprise failure modes."""

    def test_complete_25_step_campus_pilot_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(MEDIA_ROOT=media_tmp):
                self._execute_25_step_pilot()

    def _execute_25_step_pilot(self) -> None:
        # 1. Organization creation + 2. University Admin setup via onboard_campus
        out = io.StringIO()
        call_command(
            "onboard_campus",
            name="Phase 13 Pilot University",
            slug="p13-pilot",
            code="P13P",
            domain="p13.edu",
            admin_email="admin@p13.edu",
            tpo_email="tpo@p13.edu",
            pilot_demo_cohort=False,
            stdout=out,
        )
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["badges_seeded"], 113)
        inst = Institution.objects.get(code="P13P")
        admin_user = User.objects.get(email="admin@p13.edu")
        tpo_user = User.objects.get(email="tpo@p13.edu")

        with db_tenant_context(inst.id):
            dept = Department.objects.create(institution=inst, code="CSE", name="Computer Science")

        # 3. Student invitation & token acceptance + Recruiter setup
        stu_user = User.objects.create_user(
            email="student1@p13.edu", password="Password!2026", full_name="Pilot Student"
        )
        rec_user = User.objects.create_user(
            email="recruiter@acme.test", password="Password!2026", full_name="Acme Recruiter"
        )
        self.client.force_authenticate(user=admin_user)
        inv_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/invitations/",
            {"email": "student1@p13.edu", "role": "student", "ttl_hours": 48},
            format="json",
        )
        self.assertEqual(inv_res.status_code, status.HTTP_201_CREATED)
        raw_invite_token = inv_res.data["invite_token"]

        with db_tenant_context(inst.id):
            InstitutionMembership.objects.create(
                institution=inst, user=rec_user, role=MembershipRole.RECRUITER
            )

        # 4. Student login + invitation acceptance
        self.client.force_authenticate(user=stu_user)
        acc_inv = self.client.post(
            "/api/v1/accounts/invitations/accept/",
            {"token": raw_invite_token},
            format="json",
        )
        self.assertEqual(acc_inv.status_code, status.HTTP_200_OK)
        self.assertEqual(acc_inv.data["role"], MembershipRole.STUDENT)

        # 5. Student onboarding & profile update (students cannot self-assign CGPA; TPO verifies CGPA)
        onboard_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/students/onboard/",
            {
                "enrollment_number": "P13CSE001",
                "department_ref": str(dept.id),
                "department": "Computer Science",
                "graduation_year": 2027,
                "bio": "Systems and database engineer.",
                "career_interests": ["Backend", "Databases"],
            },
            format="json",
        )
        self.assertEqual(onboard_res.status_code, status.HTTP_201_CREATED)
        student_id = onboard_res.data["id"]

        self.client.force_authenticate(user=tpo_user)
        cgpa_res = self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/students/{student_id}/",
            {"cgpa": "8.50"},
            format="json",
        )
        self.assertEqual(cgpa_res.status_code, status.HTTP_200_OK)
        self.client.force_authenticate(user=stu_user)

        # 6. Skill claim -> assessment_pending (never pre-verified)
        claim_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/competencies/",
            {"skill_name": "PostgreSQL", "category": "Databases", "claimed_level": "intermediate"},
            format="json",
        )
        self.assertEqual(claim_res.status_code, status.HTTP_201_CREATED)
        self.assertIn(
            claim_res.data["verification_state"],
            {
                SkillCompetency.VerificationState.CLAIMED,
                SkillCompetency.VerificationState.ASSESSMENT_PENDING,
            },
        )
        comp_id = claim_res.data["id"]

        # 7. Evidence submission + AV boundary + SHA-256 + 8. Revision preservation
        ev_v1 = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/",
            {
                "kind": "repository",
                "title": "PostgreSQL RLS Benchmark",
                "summary": "Multi-tenant schema with composite keys and pg_dump restore test.",
                "claimed_skills": "PostgreSQL",
                "attachment": SimpleUploadedFile("rls_v1.pdf", b"%PDF-1.4\nRLSv1\n%%EOF\n", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(ev_v1.status_code, status.HTTP_201_CREATED)
        ev_id = ev_v1.data["id"]
        v1_sha = ev_v1.data["file_sha256"]

        ev_v2 = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/{ev_id}/resubmit/",
            {
                "summary": "Added partitioned audit table & SHA-256 verification.",
                "attachment": SimpleUploadedFile("rls_v2.pdf", b"%PDF-1.4\nRLSv2\n%%EOF\n", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(ev_v2.status_code, status.HTTP_200_OK)
        self.assertEqual(ev_v2.data["version"], 2)
        self.assertNotEqual(ev_v2.data["file_sha256"], v1_sha)
        revs = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/evidence/{ev_id}/revisions/")
        self.assertEqual(revs.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(revs.data), 1)

        # 9. Evidence intelligence analysis (TPO)
        self.client.force_authenticate(user=tpo_user)
        ana_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/{ev_id}/analyze/",
            format="json",
        )
        self.assertEqual(ana_res.status_code, status.HTTP_200_OK)

        # 10 & 11. Assessment assignment + randomized challenge + 12. Start attempt
        with db_tenant_context(inst.id):
            assessment = PracticalAssessment.objects.create(
                institution=inst,
                title="PostgreSQL Tenant Isolation Practical",
                target_skill="PostgreSQL",
                difficulty="intermediate",
                prompt_spec="Implement strict tenant scoping query.",
                created_by=tpo_user,
            )
            QuestionBankItem.objects.create(
                institution=inst,
                skill_name="PostgreSQL",
                difficulty="intermediate",
                title="Parameterized RLS Policy Query",
                prompt_template="Write query using {{table}} with institution_id.",
                parameter_pool={"table": ["evidence_evidenceartifact"]},
                starter_code="def scope(inst_id): return inst_id",
                evaluation_rubric=["Always scope by institution_id"],
                created_by=tpo_user,
            )
            assignment = AssessmentAssignment.objects.create(
                institution=inst,
                assessment=assessment,
                student_id=student_id,
                user=stu_user,
                target_skill="PostgreSQL",
                created_by=tpo_user,
            )

        self.client.force_authenticate(user=stu_user)
        start_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/assignments/{assignment.id}/start/",
            format="json",
        )
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data["id"]

        # 13. Submit practical code (runs plagiarism + defense generation) + 14. Code Defense submission
        sub_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/attempts/{attempt_id}/submit/",
            {
                "submitted_code": "def scope(inst_id, qs):\n    return qs.filter(institution_id=inst_id)\n",
                "submitted_answers": {"q1": "Filter every queryset server-side using verified membership."},
                "submission_notes": "Submitted tenant isolation code.",
            },
            format="json",
        )
        self.assertEqual(sub_res.status_code, status.HTTP_200_OK)
        questions = sub_res.data.get("code_defense_questions") or []
        self.assertGreaterEqual(len(questions), 1)

        def_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/attempts/{attempt_id}/defense/",
            {
                "answers": [
                    {
                        "question_id": q.get("id", f"q-{i}"),
                        "answer": "Enforces institutional tenant scoping via server-verified membership ID.",
                    }
                    for i, q in enumerate(questions)
                ]
            },
            format="json",
        )
        self.assertEqual(def_res.status_code, status.HTTP_200_OK)

        # 15 & 16. TPO human evaluation -> competency verified + evidence verified + badge evaluation
        self.client.force_authenticate(user=tpo_user)
        rev_att = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/attempts/{attempt_id}/review/",
            {"status": "passed", "score": 92, "evaluator_notes": "Passed practical + defense."},
            format="json",
        )
        self.assertEqual(rev_att.status_code, status.HTTP_200_OK)

        ver_ev = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/{ev_id}/verify/",
            {"verification_status": "verified", "notes": "Verified v2 proof."},
            format="json",
        )
        self.assertEqual(ver_ev.status_code, status.HTTP_200_OK)

        eval_badges = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/badges/evaluate/",
            {"student_id": student_id},
            format="json",
        )
        self.assertEqual(eval_badges.status_code, status.HTTP_200_OK)
        with db_tenant_context(inst.id):
            self.assertGreaterEqual(
                StudentBadgeAward.objects.filter(institution=inst, student_id=student_id).count(),
                1,
            )

        # 17. Student consent toggle ON -> 18. Recruiter discovery
        self.client.force_authenticate(user=stu_user)
        self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/students/me/",
            {"is_recruiter_visible": True},
            format="json",
        )
        self.client.force_authenticate(user=rec_user)
        disc = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/students/")
        self.assertEqual(len(disc.data), 1)

        # Verify badge public URL cleanly
        stu_badges = self.client.get(
            f"/api/v1/tenants/institutions/{inst.id}/badges/?student_id={student_id}&scope=all"
        )
        self.assertEqual(stu_badges.status_code, status.HTTP_200_OK)
        earned = stu_badges.data["earned"]
        self.assertGreaterEqual(len(earned), 1)
        ver_code = earned[0]["verification_code"]
        pub_ver = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/badges/verify/{ver_code}/")
        self.assertEqual(pub_ver.status_code, status.HTTP_200_OK)
        self.assertTrue(pub_ver.data["verified"])

        # 19 & 20. Job drive creation + Student application + TPO approval
        drive_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/drives/",
            {
                "company_name": "Acme Cloud",
                "role_title": "Database Engineer",
                "min_cgpa": "6.50",
                "required_skills": ["PostgreSQL"],
                "openings": 2,
                "package_lpa": "16 LPA",
                "location": "Bengaluru",
            },
            format="json",
        )
        self.assertEqual(drive_res.status_code, status.HTTP_201_CREATED)
        drive_id = drive_res.data["id"]

        self.client.force_authenticate(user=stu_user)
        apply_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/drives/{drive_id}/apply/",
            format="json",
        )
        self.assertEqual(apply_res.status_code, status.HTTP_201_CREATED)
        app_id = apply_res.data["id"]

        self.client.force_authenticate(user=tpo_user)
        dec_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Verified PostgreSQL badge & passing defense."},
            format="json",
        )
        self.assertEqual(dec_res.status_code, status.HTTP_200_OK)

        # 21. Recruiter interview schedule + reschedule + complete
        self.client.force_authenticate(user=rec_user)
        iv_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/interviews/",
            {
                "application_id": app_id,
                "round_number": 1,
                "stage": "technical",
                "scheduled_at": (timezone.now() + timedelta(days=2)).isoformat(),
                "interviewer_name": "Acme Lead",
            },
            format="json",
        )
        self.assertEqual(iv_res.status_code, status.HTTP_201_CREATED)
        iv_id = iv_res.data["id"]

        resched = self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/placements/interviews/{iv_id}/",
            {
                "status": "rescheduled",
                "scheduled_at": (timezone.now() + timedelta(days=3)).isoformat(),
                "notes": "Shifted by 24h for panelist sync.",
            },
            format="json",
        )
        self.assertEqual(resched.status_code, status.HTTP_200_OK)
        self.assertEqual(resched.data["status"], "rescheduled")

        comp_iv = self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/placements/interviews/{iv_id}/",
            {"status": "completed", "technical_score": 94, "recommendation": "strong_yes", "feedback": "Strong RLS depth."},
            format="json",
        )
        self.assertEqual(comp_iv.status_code, status.HTTP_200_OK)

        # 22 & 23. Recruiter draft offer -> TPO release -> 24. Student accept
        off_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/offers/",
            {"application_id": app_id, "compensation_lpa": "16 LPA", "compensation_details": "Base + bonus"},
            format="json",
        )
        self.assertEqual(off_res.status_code, status.HTTP_201_CREATED)
        offer_id = off_res.data["id"]

        self.client.force_authenticate(user=tpo_user)
        rel_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/offers/{offer_id}/action/",
            {"action": "approve_and_release"},
            format="json",
        )
        self.assertEqual(rel_res.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=stu_user)
        acc_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/offers/{offer_id}/action/",
            {"action": "accept"},
            format="json",
        )
        self.assertEqual(acc_res.status_code, status.HTTP_200_OK)
        self.assertEqual(acc_res.data["status"], PlacementOffer.Status.ACCEPTED)

        # 25. Institutional report & CSV/XLSX exports + immutable Audit ledger verification
        self.client.force_authenticate(user=tpo_user)
        rep = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/placements/reports/")
        self.assertEqual(rep.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(rep.data["summary"]["students_placed"], 1)
        csv_exp = self.client.get(
            f"/api/v1/tenants/institutions/{inst.id}/placements/reports/export/?type=summary&export_format=csv"
        )
        self.assertEqual(csv_exp.status_code, status.HTTP_200_OK)
        xlsx_exp = self.client.get(
            f"/api/v1/tenants/institutions/{inst.id}/placements/reports/export/?type=summary&export_format=xlsx"
        )
        self.assertEqual(xlsx_exp.status_code, status.HTTP_200_OK)

        with db_tenant_context(inst.id):
            self.assertGreaterEqual(AuditEvent.objects.filter(institution=inst).count(), 10)

    def test_section_12_strict_edge_cases_consent_withdrawal_badge_revocation_and_offer_expiry(self) -> None:
        inst_a = Institution.objects.create(name="Edge Alpha", slug="edge-a", code="EA13")
        inst_b = Institution.objects.create(name="Edge Beta", slug="edge-b", code="EB13")
        admin = User.objects.create_user(email="admin@ea13.edu", password="Password!2026")
        tpo = User.objects.create_user(email="tpo@ea13.edu", password="Password!2026")
        stu = User.objects.create_user(email="stu@ea13.edu", password="Password!2026")
        rec = User.objects.create_user(email="rec@ea13.edu", password="Password!2026")
        with db_tenant_context(inst_a.id):
            InstitutionMembership.objects.create(institution=inst_a, user=admin, role=MembershipRole.UNIVERSITY_ADMIN)
            InstitutionMembership.objects.create(institution=inst_a, user=tpo, role=MembershipRole.TP_OFFICER)
            InstitutionMembership.objects.create(institution=inst_a, user=stu, role=MembershipRole.STUDENT)
            InstitutionMembership.objects.create(institution=inst_a, user=rec, role=MembershipRole.RECRUITER)
            profile = StudentProfile.objects.create(
                institution=inst_a,
                user=stu,
                enrollment_number="EA13001",
                department="CSE",
                graduation_year=2027,
                cgpa="8.50",
                is_recruiter_visible=True,
            )
            drive = PlacementDrive.objects.create(
                institution=inst_a,
                company_name="Beta Corp",
                role_title="SDE",
                min_cgpa="7.00",
                required_skills=["Python"],
                created_by=rec,
            )
            comp = SkillCompetency.objects.create(
                institution=inst_a,
                user=stu,
                student=profile,
                skill_name="Python",
                claimed_level="intermediate",
                verification_state=SkillCompetency.VerificationState.PENDING_HUMAN_APPROVAL,
            )

        # Duplicate application prevented + unauthorized cross-tenant blocked
        self.client.force_authenticate(user=stu)
        self.assertEqual(
            self.client.get(f"/api/v1/tenants/institutions/{inst_b.id}/students/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Student cannot self-verify competency
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{inst_a.id}/competencies/{comp.id}/review/",
                {"verification_state": "verified", "verified_level": "expert"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        ap1 = self.client.post(f"/api/v1/tenants/institutions/{inst_a.id}/placements/drives/{drive.id}/apply/", format="json")
        self.assertEqual(ap1.status_code, status.HTTP_201_CREATED)
        ap_dup = self.client.post(f"/api/v1/tenants/institutions/{inst_a.id}/placements/drives/{drive.id}/apply/", format="json")
        self.assertEqual(ap_dup.status_code, status.HTTP_200_OK)
        self.assertEqual(ap_dup.data["id"], ap1.data["id"])
        with db_tenant_context(inst_a.id):
            self.assertEqual(DriveApplication.objects.filter(drive=drive, student=profile).count(), 1)
        app_id = ap1.data["id"]

        self.client.force_authenticate(user=tpo)
        dec_res_2 = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Approved for Section 12 audit."},
            format="json",
        )
        self.assertEqual(dec_res_2.status_code, status.HTTP_200_OK)

        # Award & revoke badge -> public verify returns 404 (revoked=True) and recruiter excludes it
        self.client.force_authenticate(user=tpo)
        rev_comp = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/competencies/{comp.id}/review/",
            {"verification_state": "verified", "verified_level": "intermediate", "rationale": "Verified."},
            format="json",
        )
        self.assertEqual(rev_comp.status_code, status.HTTP_200_OK)
        ev_b = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/badges/evaluate/",
            {"student_id": str(profile.id)},
            format="json",
        )
        self.assertEqual(ev_b.status_code, status.HTTP_200_OK)
        with db_tenant_context(inst_a.id):
            award = StudentBadgeAward.objects.filter(institution=inst_a, student=profile).first()
            self.assertIsNotNone(award)
            award_id = award.id
            ver_code = award.verification_code

        # Non-admin TPO cannot revoke badge; University Admin CAN revoke cleanly
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{inst_a.id}/badges/awards/{award_id}/revoke/",
                {"reason": "Attempted without admin role."},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=admin)
        rev_b = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/badges/awards/{award_id}/revoke/",
            {"reason": "Superseded during audit."},
            format="json",
        )
        self.assertEqual(rev_b.status_code, status.HTTP_200_OK)
        pub_rev = self.client.get(f"/api/v1/tenants/institutions/{inst_a.id}/badges/verify/{ver_code}/")
        self.assertEqual(pub_rev.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(pub_rev.data["verified"])
        global_rev = self.client.get(f"/api/v1/badges/verify/{ver_code}/")
        self.assertEqual(global_rev.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(global_rev.data["revoked"])

        # Expired offer auto-withdraws cleanly on student accept
        self.client.force_authenticate(user=rec)
        off_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/placements/offers/",
            {
                "application_id": app_id,
                "compensation_lpa": "12 LPA",
                "expires_at": (timezone.now() - timedelta(days=1)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(off_res.status_code, status.HTTP_201_CREATED)
        exp_offer_id = off_res.data["id"]

        self.client.force_authenticate(user=tpo)
        self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/placements/offers/{exp_offer_id}/action/",
            {"action": "approve_and_release"},
            format="json",
        )
        self.client.force_authenticate(user=stu)
        exp_acc = self.client.post(
            f"/api/v1/tenants/institutions/{inst_a.id}/placements/offers/{exp_offer_id}/action/",
            {"action": "accept"},
            format="json",
        )
        self.assertEqual(exp_acc.status_code, status.HTTP_400_BAD_REQUEST)
        with db_tenant_context(inst_a.id):
            self.assertEqual(PlacementOffer.objects.get(id=exp_offer_id).status, PlacementOffer.Status.WITHDRAWN)

        # Consent withdrawal blocks recruiter immediately
        self.client.force_authenticate(user=stu)
        self.client.patch(
            f"/api/v1/tenants/institutions/{inst_a.id}/students/me/",
            {"is_recruiter_visible": False},
            format="json",
        )
        self.client.force_authenticate(user=rec)
        self.assertEqual(len(self.client.get(f"/api/v1/tenants/institutions/{inst_a.id}/students/").data), 0)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{inst_a.id}/placements/interviews/",
                {
                    "application_id": app_id,
                    "round_number": 1,
                    "stage": "technical",
                    "scheduled_at": (timezone.now() + timedelta(days=1)).isoformat(),
                    "interviewer_name": "Panel",
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
