"""Regression suite proving all P0/P1 Product Audit state-machine, race, consent, and governance fixes."""

from datetime import timedelta

from django.db import connection
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assessments.models import (
    AssessmentAssignment,
    AssessmentAttempt,
    PracticalAssessment,
    QuestionBankItem,
)
from billing.models import TenantSubscription
from billing.service import get_or_init_subscription
from competencies.models import SkillCompetency
from placements.models import (
    DriveApplication,
    InterviewRound,
    PlacementDrive,
    PlacementOffer,
)
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class ProductAuditFixesRegressionTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(
            name="Audit Tech", slug="audit-tech", code="AUDT"
        )
        self.admin_user = User.objects.create_user(
            email="admin@audt.edu", password="Password!123", full_name="Admin One"
        )
        self.tpo_user = User.objects.create_user(
            email="tpo@audt.edu", password="Password!123", full_name="TPO One"
        )
        self.rec_user = User.objects.create_user(
            email="rec@audt.edu", password="Password!123", full_name="Rec One"
        )
        self.stu_user = User.objects.create_user(
            email="stu@audt.edu", password="Password!123", full_name="Student One"
        )
        self.invitee_user = User.objects.create_user(
            email="invitee@audt.edu", password="Password!123", full_name="Invitee One"
        )

        with db_tenant_context(self.inst.id):
            self.admin_mem = InstitutionMembership.objects.create(
                institution=self.inst,
                user=self.admin_user,
                role=MembershipRole.UNIVERSITY_ADMIN,
            )
            InstitutionMembership.objects.create(
                institution=self.inst,
                user=self.tpo_user,
                role=MembershipRole.TP_OFFICER,
            )
            InstitutionMembership.objects.create(
                institution=self.inst,
                user=self.rec_user,
                role=MembershipRole.RECRUITER,
            )
            InstitutionMembership.objects.create(
                institution=self.inst,
                user=self.stu_user,
                role=MembershipRole.STUDENT,
            )
            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu_user,
                enrollment_number="AUD001",
                department="CSE",
                cgpa="8.20",
                status=StudentProfile.Status.ACTIVE,
                is_recruiter_visible=True,
            )

    def test_competency_review_atomicity_and_reclaim_protection(self) -> None:
        with db_tenant_context(self.inst.id):
            comp = SkillCompetency.objects.create(
                institution=self.inst,
                user=self.stu_user,
                student=self.student,
                skill_name="Django",
                verification_state=SkillCompetency.VerificationState.CLAIMED,
            )

        # Invalid direct jump CLAIMED -> VERIFIED must fail 400 and leave verified_by unset!
        self.client.force_authenticate(user=self.tpo_user)
        bad_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/{comp.id}/review/",
            {"verification_state": "verified", "rationale": "Bypass"},
            format="json",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)
        with db_tenant_context(self.inst.id):
            comp.refresh_from_db()
            self.assertEqual(comp.verification_state, SkillCompetency.VerificationState.CLAIMED)
            self.assertIsNone(comp.verified_by)
            self.assertIsNone(comp.verified_at)
            # Advance validly to VERIFIED
            comp.transition_to(SkillCompetency.VerificationState.ASSESSED, actor=self.tpo_user, actor_type="user")
            comp.transition_to(SkillCompetency.VerificationState.VERIFIED, actor=self.tpo_user, actor_type="user")

        # Re-claiming an already verified skill must return 409 Conflict
        self.client.force_authenticate(user=self.stu_user)
        reclaim = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/",
            {"skill_name": "Django", "category": "Backend", "claimed_level": "beginner"},
            format="json",
        )
        self.assertEqual(reclaim.status_code, status.HTTP_409_CONFLICT)

    def test_assessment_timer_expiry_double_submit_and_unsubmitted_review_guard(self) -> None:
        with db_tenant_context(self.inst.id):
            pa = PracticalAssessment.objects.create(
                institution=self.inst,
                title="Django Security Lab",
                target_skill="Django",
                prompt_spec="Verify tenant scope.",
            )
            QuestionBankItem.objects.create(
                institution=self.inst,
                skill_name="Django",
                title="Tenant Filter",
                prompt_template="Scope {{m}}",
                parameter_pool={"m": ["Student"]},
                expected_outcomes=["institution_id"],
            )
            assign = AssessmentAssignment.objects.create(
                institution=self.inst,
                student=self.student,
                user=self.stu_user,
                assessment=pa,
                target_skill="Django",
                max_attempts=2,
            )
            expired_attempt = AssessmentAttempt.objects.create(
                institution=self.inst,
                assignment=assign,
                assessment=pa,
                user=self.stu_user,
                student=self.student,
                attempt_number=1,
                started_at=timezone.now() - timedelta(hours=2),
                expires_at=timezone.now() - timedelta(minutes=5),
                status=AssessmentAttempt.Status.ASSIGNED,
            )
            assign.attempts_used = 1
            assign.save(update_fields=["attempts_used"])

        # Officer cannot review an unsubmitted ASSIGNED attempt
        self.client.force_authenticate(user=self.tpo_user)
        unsub_rev = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{expired_attempt.id}/review/",
            {"status": "passed", "score": 90, "evaluator_notes": "Premature"},
            format="json",
        )
        self.assertEqual(unsub_rev.status_code, status.HTTP_400_BAD_REQUEST)

        # Student cannot submit after attempt.expires_at
        self.client.force_authenticate(user=self.stu_user)
        late_sub = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{expired_attempt.id}/submit/",
            {"submitted_code": "print('late')"},
            format="json",
        )
        self.assertEqual(late_sub.status_code, status.HTTP_400_BAD_REQUEST)

        # Double-submit on non-ASSIGNED attempt returns 409 Conflict
        dup_sub = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{expired_attempt.id}/submit/",
            {"submitted_code": "print('again')"},
            format="json",
        )
        self.assertEqual(dup_sub.status_code, status.HTTP_409_CONFLICT)

        # Starting again allocates attempt #2 because attempt #1 expired
        next_start = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/assignments/{assign.id}/start/"
        )
        self.assertEqual(next_start.status_code, status.HTTP_201_CREATED)
        self.assertEqual(next_start.data["attempt_number"], 2)

    def test_placement_eligibility_consent_withdrawal_interview_and_offer_expiry(self) -> None:
        # Invalid CGPA drive rejected
        self.client.force_authenticate(user=self.tpo_user)
        bad_drive = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/",
            {"company_name": "BadCo", "role_title": "Dev", "min_cgpa": "14.50"},
            format="json",
        )
        self.assertEqual(bad_drive.status_code, status.HTTP_400_BAD_REQUEST)

        with db_tenant_context(self.inst.id):
            high_drive = PlacementDrive.objects.create(
                institution=self.inst,
                company_name="HighCGPA Corp",
                role_title="Backend Eng",
                min_cgpa="9.00",
                created_by=self.rec_user,
            )
            ok_drive = PlacementDrive.objects.create(
                institution=self.inst,
                company_name="Match Corp",
                role_title="API Eng",
                min_cgpa="7.50",
                created_by=self.rec_user,
            )

        self.client.force_authenticate(user=self.stu_user)
        # Student with 8.20 CGPA cannot apply to 9.00 drive
        ineligible = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/{high_drive.id}/apply/"
        )
        self.assertEqual(ineligible.status_code, status.HTTP_400_BAD_REQUEST)

        # Eligible apply + TPO approval
        app_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/{ok_drive.id}/apply/"
        )
        self.assertEqual(app_res.status_code, status.HTTP_201_CREATED)
        app_id = app_res.data["id"]

        self.client.force_authenticate(user=self.tpo_user)
        dec_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Verified skills and CGPA"},
            format="json",
        )
        self.assertEqual(dec_res.status_code, status.HTTP_200_OK)

        # Student withdraws consent AFTER approval -> recruiter loses interview & offer creation rights!
        self.client.force_authenticate(user=self.stu_user)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst.id}/students/me/",
                {"is_recruiter_visible": False},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

        self.client.force_authenticate(user=self.rec_user)
        blocked_iv = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/interviews/",
            {
                "application_id": app_id,
                "round_number": 1,
                "stage": "technical",
                "scheduled_at": (timezone.now() + timedelta(days=1)).isoformat(),
                "interviewer_name": "Panel",
            },
            format="json",
        )
        self.assertEqual(blocked_iv.status_code, status.HTTP_403_FORBIDDEN)

        blocked_offer = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/",
            {"application_id": app_id, "compensation_lpa": "14 LPA"},
            format="json",
        )
        self.assertEqual(blocked_offer.status_code, status.HTTP_403_FORBIDDEN)

        # Restore consent, verify expired offer rejection & terminal interview lock
        with db_tenant_context(self.inst.id):
            self.student.is_recruiter_visible = True
            self.student.save(update_fields=["is_recruiter_visible"])
            iv = InterviewRound.objects.create(
                institution=self.inst,
                application_id=app_id,
                drive=ok_drive,
                student=self.student,
                scheduled_at=timezone.now() + timedelta(days=1),
                interviewer_name="Panel",
                status=InterviewRound.Status.COMPLETED,
            )
            expired_offer = PlacementOffer.objects.create(
                institution=self.inst,
                application_id=app_id,
                drive=ok_drive,
                student=self.student,
                role_title="API Eng",
                compensation_lpa="14 LPA",
                status=PlacementOffer.Status.RELEASED,
                expires_at=timezone.now() - timedelta(minutes=10),
                offered_by=self.rec_user,
            )

        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/interviews/{iv.id}/",
                {"status": "scheduled"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )

        self.client.force_authenticate(user=self.stu_user)
        exp_acc = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{expired_offer.id}/action/",
            {"action": "accept"},
            format="json",
        )
        self.assertEqual(exp_acc.status_code, status.HTTP_400_BAD_REQUEST)
        with db_tenant_context(self.inst.id):
            expired_offer.refresh_from_db()
            self.assertEqual(expired_offer.status, PlacementOffer.Status.WITHDRAWN)

    def test_last_admin_lockout_guard_invitations_and_past_due_quota(self) -> None:
        self.client.force_authenticate(user=self.admin_user)
        # Deactivating or demoting last active University Admin must fail 409 Conflict
        demote = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst.id}/memberships/{self.admin_mem.id}/",
            {"role": "tp_officer"},
            format="json",
        )
        self.assertEqual(demote.status_code, status.HTTP_409_CONFLICT)

        # Admin issues token-hashed invitation for invitee@audt.edu
        inv_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/invitations/",
            {"email": "invitee@audt.edu", "role": "university_admin", "ttl_hours": 24},
            format="json",
        )
        self.assertEqual(inv_res.status_code, status.HTTP_201_CREATED)
        raw_token = inv_res.data["invite_token"]

        # Wrong user cannot accept invitee's token (404 via PG16 RLS; 400 app check on SQLite)
        self.client.force_authenticate(user=self.stu_user)
        wrong_res = self.client.post(
            "/api/v1/accounts/invitations/accept/",
            {"token": raw_token},
            format="json",
        )
        expected_wrong = (
            status.HTTP_404_NOT_FOUND
            if connection.vendor == "postgresql"
            else status.HTTP_400_BAD_REQUEST
        )
        self.assertEqual(wrong_res.status_code, expected_wrong)

        # Matching invitee accepts and gains active second admin membership
        self.client.force_authenticate(user=self.invitee_user)
        acc = self.client.post(
            "/api/v1/accounts/invitations/accept/",
            {"token": raw_token},
            format="json",
        )
        self.assertEqual(acc.status_code, status.HTTP_200_OK)
        self.assertEqual(acc.data["role"], "university_admin")

        # Now original admin CAN be demoted cleanly because a 2nd active admin exists
        self.client.force_authenticate(user=self.admin_user)
        ok_demote = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst.id}/memberships/{self.admin_mem.id}/",
            {"role": "tp_officer"},
            format="json",
        )
        self.assertEqual(ok_demote.status_code, status.HTTP_200_OK)

        # Billing PAST_DUE blocks new student creation cleanly with 402
        with db_tenant_context(self.inst.id):
            sub = get_or_init_subscription(self.inst)
            sub.status = TenantSubscription.Status.PAST_DUE
            sub.save(update_fields=["status"])

        self.client.force_authenticate(user=self.tpo_user)
        blocked_stu = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/students/",
            {
                "email": "blocked@audt.edu",
                "full_name": "Blocked Stu",
                "enrollment_number": "AUD999",
                "department": "CSE",
            },
            format="json",
        )
        self.assertEqual(blocked_stu.status_code, 402)
