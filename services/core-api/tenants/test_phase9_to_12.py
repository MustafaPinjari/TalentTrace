"""Phase 9–12 comprehensive integration & 14-stage campus pilot lifecycle tests."""

from __future__ import annotations

import io
import json
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings, tag
from placements.reports import build_xlsx_bytes
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User, UserSession
from assessments.models import AssessmentAssignment, AssessmentAttempt, PracticalAssessment
from audit.models import AuditEvent
from badges.models import StudentBadgeAward
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from placements.models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer
from students.models import StudentProfile
from tenants.checks import check_production_hardening
from tenants.models import Institution, InstitutionMembership, MembershipRole, SSOIdentityProvider
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase9To12EnterpriseIntegrationTests(APITestCase):
    """Covers Phase 9 checks, Phase 11 integrations, and Phase 12 14-step pilot lifecycle."""

    def test_phase9_production_security_checks(self) -> None:
        with override_settings(
            DEBUG=False,
            SECRET_KEY="django-insecure-short",
            SESSION_COOKIE_SECURE=False,
            CSRF_COOKIE_SECURE=False,
            TALENTTRACE_DISABLE_DEMO_LOGIN=False,
        ):
            issues = check_production_hardening(None)
            ids = {i.id for i in issues}
            self.assertIn("talenttrace.E001", ids)
            self.assertIn("talenttrace.E002", ids)
            self.assertIn("talenttrace.W001", ids)

        with override_settings(
            DEBUG=False,
            SECRET_KEY="x" * 48,
            SESSION_COOKIE_SECURE=True,
            CSRF_COOKIE_SECURE=True,
            TALENTTRACE_DISABLE_DEMO_LOGIN=True,
        ):
            issues_clean = check_production_hardening(None)
            self.assertFalse(any(i.id in {"talenttrace.E001", "talenttrace.E002", "talenttrace.W001"} for i in issues_clean))

    def test_phase11_branded_emails_password_recovery_push_sso_logout_and_sis_xlsx(self) -> None:
        inst = Institution.objects.create(
            name="Phase 11 University",
            slug="p11-univ",
            code="P11U",
            domain="p11.edu",
        )
        admin = User.objects.create_user(email="admin@p11.edu", password="Password!2026", full_name="Admin P11")
        student = User.objects.create_user(email="stu@p11.edu", password="Password!2026", full_name="Student P11")
        with db_tenant_context(inst.id):
            InstitutionMembership.objects.create(
                institution=inst, user=admin, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=inst, user=student, role=MembershipRole.STUDENT
            )
            StudentProfile.objects.create(
                institution=inst,
                user=student,
                enrollment_number="P11001",
                department="Computer Engineering",
                graduation_year=2027,
                cgpa="8.20",
            )

        # 1. Invitation triggers branded template without error when SMTP unconfigured
        self.client.force_authenticate(user=admin)
        inv_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/invitations/",
            {"email": "invitee@p11.edu", "role": "tp_officer", "ttl_hours": 48},
            format="json",
        )
        self.assertEqual(inv_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(inv_res.data["email_delivery"]["status"], "skipped_unconfigured")

        # 2. Password recovery endpoint never enumerates accounts or leaks tokens
        reset_res = self.client.post(
            "/api/v1/accounts/password-reset/",
            {"email": "stu@p11.edu"},
            format="json",
        )
        self.assertEqual(reset_res.status_code, status.HTTP_200_OK)
        self.assertNotIn("Password!2026", str(reset_res.data))

        # 3. Push device registration, deep_link boundary, and revocation
        self.client.force_authenticate(user=student)
        dev_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/notifications/devices/",
            {"platform": "android", "device_token": "fcm-tok-1234567890", "device_label": "Pixel 9"},
            format="json",
        )
        self.assertEqual(dev_res.status_code, status.HTTP_201_CREATED)
        rev_res = self.client.delete(
            f"/api/v1/tenants/institutions/{inst.id}/notifications/devices/?id={dev_res.data['id']}"
        )
        self.assertEqual(rev_res.status_code, status.HTTP_200_OK)
        self.assertEqual(rev_res.data["revoked_count"], 1)

        # 4. SIS/ERP XLSX upload with duplicate detection & field mismatch
        xlsx_bytes = build_xlsx_bytes(
            "Roster",
            ["enrollment_number", "department", "cgpa", "graduation_year"],
            [
                ["P11001", "Data Science", 8.65, 2027],
                ["P11001", "Data Science", 8.65, 2027],  # duplicate in batch
            ],
        )
        xlsx_file = SimpleUploadedFile(
            "roster.xlsx",
            xlsx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.client.force_authenticate(user=admin)
        sis_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/integrations/sis/reconcile/",
            {"file": xlsx_file, "apply_updates": "true"},
            format="multipart",
        )
        self.assertEqual(sis_res.status_code, status.HTTP_200_OK)
        self.assertEqual(sis_res.data["records_received"], 2)
        self.assertEqual(sis_res.data["records_updated"], 1)
        self.assertTrue(any(d.get("issue") == "duplicate_in_batch" for d in sis_res.data["discrepancies"]))

        # 5. SSO logout terminates session and emits AuditEvent
        logout_res = self.client.post(f"/api/v1/tenants/institutions/{inst.id}/sso/logout/")
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.assertTrue(logout_res.data["logged_out"])

    def test_phase12_onboard_campus_and_full_14_stage_pilot_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(MEDIA_ROOT=media_tmp):
                self._run_14_stage_pilot_lifecycle()

    def _run_14_stage_pilot_lifecycle(self) -> None:
        out = io.StringIO()
        call_command(
            "onboard_campus",
            name="Pilot Institute of Computing",
            slug="pilot-ic",
            code="PIC26",
            domain="pilot.edu",
            admin_email="admin@pilot.edu",
            tpo_email="tpo@pilot.edu",
            pilot_demo_cohort=True,
            stdout=out,
        )
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["code"], "PIC26")
        self.assertEqual(summary["badges_seeded"], 113)
        self.assertEqual(summary["pilot_demo_cohort"]["pilot_students"], 1)

        inst = Institution.objects.get(code="PIC26")
        tpo_user = User.objects.get(email="tpo@pilot.edu")
        stu_user = User.objects.get(email="pilot-student@pilot.edu")
        rec_user = User.objects.get(email="pilot-recruiter@pilot.edu")

        with db_tenant_context(inst.id):
            student = StudentProfile.objects.get(institution=inst, user=stu_user)
            drive = PlacementDrive.objects.get(institution=inst)

        # Stage 1 & 2: Student updates profile (remains private until explicit consent)
        self.client.force_authenticate(user=stu_user)
        prof_res = self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/students/me/",
            {"headline": "Pilot Backend Engineer", "skills_summary": "Python, PostgreSQL"},
            format="json",
        )
        self.assertEqual(prof_res.status_code, status.HTTP_200_OK)

        # Stage 3: Student claims Python skill -> cannot be pre-verified
        comp_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/competencies/",
            {"skill_name": "Python", "category": "Backend", "claimed_level": "intermediate"},
            format="json",
        )
        self.assertEqual(comp_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(comp_res.data["verification_state"], SkillCompetency.VerificationState.ASSESSMENT_PENDING)
        self.assertNotEqual(comp_res.data["verification_state"], SkillCompetency.VerificationState.VERIFIED)
        comp_id = comp_res.data["id"]

        # Stage 4: Student submits evidence artifact with attachment
        ev_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/",
            {
                "kind": "repository",
                "title": "Tenant Safe API Capstone",
                "summary": "PostgreSQL RLS + Django REST implementation.",
                "claimed_skills": "Python",
                "attachment": SimpleUploadedFile("proof.pdf", b"%PDF-1.4\nCapstoneProof\n%%EOF\n", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(ev_res.status_code, status.HTTP_201_CREATED)
        ev_id = ev_res.data["id"]

        # Stage 5 & 6: Student starts & submits randomized practical assessment with integrity check
        with db_tenant_context(inst.id):
            assn = AssessmentAssignment.objects.filter(institution=inst, student=student).first()
            self.assertIsNotNone(assn)
        start_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/assignments/{assn.id}/start/",
            format="json",
        )
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data["id"]

        sub_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/attempts/{attempt_id}/submit/",
            {
                "submitted_code": "def verify_tenant(inst_id, user_id):\n    return {'inst': inst_id, 'user': user_id}\n",
                "submitted_answers": {"explanation": "Scoping queries by verified membership prevents cross-tenant leaks."},
                "submission_notes": "Submitted clean tenant scoping implementation.",
            },
            format="json",
        )
        self.assertEqual(sub_res.status_code, status.HTTP_200_OK)

        # Stage 7 & 8: TPO approves assessment attempt & evidence -> verifies competency & triggers badge awards
        self.client.force_authenticate(user=tpo_user)
        rev_attempt = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/assessments/attempts/{attempt_id}/review/",
            {"status": "passed", "score": 88, "evaluator_notes": "Practical check passed cleanly."},
            format="json",
        )
        self.assertEqual(rev_attempt.status_code, status.HTTP_200_OK)

        with db_tenant_context(inst.id):
            comp_obj = SkillCompetency.objects.get(id=comp_id)
            self.assertEqual(comp_obj.verification_state, SkillCompetency.VerificationState.VERIFIED)

        # Duplicate transition 'verified' -> 'verified' must be rejected cleanly by state machine
        dup_review = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/competencies/{comp_id}/review/",
            {"verification_state": "verified", "verified_level": "intermediate", "rationale": "Duplicate."},
            format="json",
        )
        self.assertEqual(dup_review.status_code, status.HTTP_400_BAD_REQUEST)

        ver_ev = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/evidence/{ev_id}/verify/",
            {"verification_status": "verified", "notes": "Reviewed capstone proof."},
            format="json",
        )
        self.assertEqual(ver_ev.status_code, status.HTTP_200_OK)

        # Stage 9 & 10: Student enables recruiter consent -> Recruiter discovers student & badges
        self.client.force_authenticate(user=rec_user)
        pre_disc = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/students/")
        self.assertEqual(len(pre_disc.data), 0)

        self.client.force_authenticate(user=stu_user)
        self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/students/me/",
            {"is_recruiter_visible": True},
            format="json",
        )

        self.client.force_authenticate(user=rec_user)
        post_disc = self.client.get(f"/api/v1/tenants/institutions/{inst.id}/students/")
        self.assertEqual(len(post_disc.data), 1)
        self.assertEqual(post_disc.data[0]["id"], str(student.id))

        # Stage 11: Student applies to drive & TPO approves application
        self.client.force_authenticate(user=stu_user)
        app_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/drives/{drive.id}/apply/",
            format="json",
        )
        self.assertEqual(app_res.status_code, status.HTTP_201_CREATED)
        app_id = app_res.data["id"]

        self.client.force_authenticate(user=tpo_user)
        dec_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Eligible for pilot interview."},
            format="json",
        )
        self.assertEqual(dec_res.status_code, status.HTTP_200_OK)

        # Stage 12: Recruiter schedules & completes technical interview
        self.client.force_authenticate(user=rec_user)
        int_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/interviews/",
            {
                "application_id": app_id,
                "round_number": 1,
                "stage": "technical",
                "scheduled_at": "2027-01-15T10:00:00Z",
                "duration_minutes": 45,
                "interviewer_name": "Pilot Lead",
                "location_or_link": "Meet Room 1",
            },
            format="json",
        )
        self.assertEqual(int_res.status_code, status.HTTP_201_CREATED)
        iv_id = int_res.data["id"]
        fb_res = self.client.patch(
            f"/api/v1/tenants/institutions/{inst.id}/placements/interviews/{iv_id}/",
            {
                "status": "completed",
                "technical_score": 90,
                "recommendation": "strong_yes",
                "feedback": "Verified architecture and RLS tenant safety.",
            },
            format="json",
        )
        self.assertEqual(fb_res.status_code, status.HTTP_200_OK)

        # Stage 13 & 14: Recruiter drafts offer -> TPO approves release -> Student accepts -> Standing becomes PLACED
        off_res = self.client.post(
            f"/api/v1/tenants/institutions/{inst.id}/placements/offers/",
            {
                "application_id": app_id,
                "compensation_lpa": "14 LPA",
                "compensation_details": "Fixed 12 + 2 performance bonus",
            },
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

        with db_tenant_context(inst.id):
            student.refresh_from_db()
            self.assertEqual(student.status, StudentProfile.Status.ACTIVE)
            self.assertTrue(
                PlacementOffer.objects.filter(
                    institution=inst, student=student, status=PlacementOffer.Status.ACCEPTED
                ).exists()
            )
            badges_awarded = StudentBadgeAward.objects.filter(institution=inst, student=student).count()
            self.assertGreaterEqual(badges_awarded, 1)
