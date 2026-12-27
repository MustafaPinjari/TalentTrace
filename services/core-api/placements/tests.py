from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from audit.models import AuditEvent
from evidence.models import EvidenceArtifact
from placements.models import DriveApplication, PlacementDrive
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context

User = get_user_model()


class PlacementWorkflowAndGovernanceTests(TestCase):
    """End-to-end tests for evidence, advisory shortlisting, and human placement decisions."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.inst = Institution.objects.create(
            name="Test Tech", slug="test-tech", code="TTEST"
        )
        self.student_user = User.objects.create_user(
            email="student@test.edu", password="Password!2026", full_name="Student A"
        )
        self.officer_user = User.objects.create_user(
            email="officer@test.edu", password="Password!2026", full_name="Officer A"
        )
        self.recruiter_user = User.objects.create_user(
            email="recruiter@test.edu", password="Password!2026", full_name="Recruiter A"
        )

        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.student_user, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.officer_user, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.recruiter_user, role=MembershipRole.RECRUITER
            )

            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.student_user,
                enrollment_number="TT001",
                department="CSE",
                cgpa="8.50",
                is_recruiter_visible=True,
            )
            self.drive = PlacementDrive.objects.create(
                institution=self.inst,
                company_name="Acme",
                role_title="Backend Engineer",
                required_skills=["Python", "Django"],
                min_cgpa="7.50",
                created_by=self.recruiter_user,
            )

    def test_evidence_to_human_approved_placement_and_recruiter_scope(self) -> None:
        # 1. Student submits evidence
        self.client.force_authenticate(user=self.student_user)
        ev_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
            {
                "kind": "repository",
                "title": "Django API",
                "source_url": "https://github.com/example/django-api",
                "summary": "Built multi-tenant Django REST API with tests.",
                "claimed_skills": ["Python", "Django"],
            },
            format="json",
        )
        self.assertEqual(ev_res.status_code, status.HTTP_201_CREATED)
        ev_id = ev_res.data["id"]
        self.assertEqual(len(ev_res.data["sha256_fingerprint"]), 64)

        # 2. Student applies to drive
        apply_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/{self.drive.id}/apply/"
        )
        self.assertEqual(apply_res.status_code, status.HTTP_201_CREATED)
        app_id = apply_res.data["id"]

        # 3. Recruiter cannot see unapproved application yet
        self.client.force_authenticate(user=self.recruiter_user)
        rec_before = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/applications/"
        )
        self.assertEqual(rec_before.status_code, status.HTTP_200_OK)
        self.assertEqual(len(rec_before.data), 0)

        # 4. Officer verifies evidence and runs advisory shortlist
        self.client.force_authenticate(user=self.officer_user)
        ver_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/verify/",
            {"verification_status": "verified", "notes": "Reviewed repo"},
            format="json",
        )
        self.assertEqual(ver_res.status_code, status.HTTP_200_OK)

        short_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/{self.drive.id}/shortlist/"
        )
        self.assertEqual(short_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            short_res.data[0]["human_decision"],
            DriveApplication.HumanDecision.PENDING,
        )
        self.assertGreater(short_res.data[0]["ai_advisory_score"], 0)

        # 5. Student cannot self-approve
        self.client.force_authenticate(user=self.student_user)
        self_approve = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Self approve"},
            format="json",
        )
        self.assertEqual(self_approve.status_code, status.HTTP_403_FORBIDDEN)

        # 6. Officer executes human decision
        self.client.force_authenticate(user=self.officer_user)
        dec_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/applications/{app_id}/decision/",
            {"human_decision": "approved", "decision_reason": "Verified skills meet bar"},
            format="json",
        )
        self.assertEqual(dec_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dec_res.data["human_decision"], "approved")

        # 7. Recruiter now sees the approved + consented candidate
        self.client.force_authenticate(user=self.recruiter_user)
        rec_after = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/applications/"
        )
        self.assertEqual(rec_after.status_code, status.HTTP_200_OK)
        self.assertEqual(len(rec_after.data), 1)

        # 8. Audit chain validates cleanly
        with db_tenant_context(self.inst.id):
            valid, count = AuditEvent.verify_chain(self.inst.id)
        self.assertTrue(valid)
        self.assertGreaterEqual(count, 4)

        # 9. Phase 3D: Schedule Interview Round, Record Feedback, Create & Release Offer, Accept Offer, Export CSV/XLSX
        iv_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/interviews/",
            {
                "application_id": app_id,
                "round_number": 1,
                "stage": "technical",
                "scheduled_at": "2026-12-30T10:00:00Z",
                "duration_minutes": 45,
                "interviewer_name": "Recruiter Panel",
                "location_or_link": "Meet Room 1",
            },
            format="json",
        )
        self.assertEqual(iv_res.status_code, status.HTTP_201_CREATED)
        iv_id = iv_res.data["id"]

        fb_res = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/interviews/{iv_id}/",
            {
                "status": "completed",
                "technical_score": 91,
                "recommendation": "strong_yes",
                "feedback": "Strong Django query optimization and transaction safety understanding.",
            },
            format="json",
        )
        self.assertEqual(fb_res.status_code, status.HTTP_200_OK)
        self.assertEqual(fb_res.data["status"], "completed")

        # Recruiter creates offer -> starts pending_approval
        offer_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/",
            {
                "application_id": app_id,
                "compensation_lpa": "16 LPA",
                "compensation_details": "Fixed 14 + 2 bonus",
            },
            format="json",
        )
        self.assertEqual(offer_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(offer_res.data["status"], "pending_approval")
        offer_id = offer_res.data["id"]

        # Recruiter cannot self-approve & release offer (403)
        rec_rel = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{offer_id}/action/",
            {"action": "approve_and_release"},
            format="json",
        )
        self.assertEqual(rec_rel.status_code, status.HTTP_403_FORBIDDEN)

        # TPO approves & releases offer
        self.client.force_authenticate(user=self.officer_user)
        tpo_rel = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{offer_id}/action/",
            {"action": "approve_and_release", "notes": "Approved for campus release"},
            format="json",
        )
        self.assertEqual(tpo_rel.status_code, status.HTTP_200_OK)
        self.assertEqual(tpo_rel.data["status"], "released")

        # Student lists own interviews and offers (regression guard for owner_field="student__user")
        self.client.force_authenticate(user=self.student_user)
        stu_int = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/interviews/"
        )
        self.assertEqual(stu_int.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(stu_int.data), 1)
        stu_off = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/"
        )
        self.assertEqual(stu_off.status_code, status.HTTP_200_OK)
        self.assertEqual(stu_off.data[0]["id"], offer_id)

        # Student accepts offer -> standing becomes placed
        stu_acc = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{offer_id}/action/",
            {"action": "accept", "notes": "Excited to join!"},
            format="json",
        )
        self.assertEqual(stu_acc.status_code, status.HTTP_200_OK)
        self.assertEqual(stu_acc.data["status"], "accepted")

        # Reports & CSV/XLSX exports (TPO allowed, Student blocked)
        stu_rep = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/reports/export/?type=offers&export_format=csv"
        )
        self.assertEqual(stu_rep.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.officer_user)
        csv_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/reports/export/?type=offers&export_format=csv"
        )
        self.assertEqual(csv_res.status_code, status.HTTP_200_OK)
        self.assertIn("16 LPA", csv_res.content.decode("utf-8"))

        xlsx_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/reports/export/?type=offers&export_format=xlsx"
        )
        self.assertEqual(xlsx_res.status_code, status.HTTP_200_OK)
        self.assertEqual(xlsx_res.content[:2], b"PK")
