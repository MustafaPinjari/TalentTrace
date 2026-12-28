"""Phase 14 Independent QA, Security Assurance, Evidence Integrity, Badge & Concurrency Audit Tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import io
import tempfile
import zipfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase, override_settings, tag
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from accounts.models import User, UserSession
from audit.models import AuditEvent
from badges.catalog import ALL_BADGE_SPECS
from badges.engine import ensure_badge_catalog
from badges.models import BadgeDefinition, StudentBadgeAward
from evidence.models import EvidenceArtifact
from placements.models import DriveApplication, InterviewRound, PlacementDrive, PlacementOffer
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase14IndependentAuditTests(APITestCase):
    """Verifies Phases 3, 4, 5, and 6 security & business-logic invariants under adversarial tests."""

    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="P14 Audit Univ", slug="p14-univ", code="P14U")
        self.inst_other = Institution.objects.create(name="P14 Other Univ", slug="p14-other", code="P14O")
        self.admin = User.objects.create_user(email="admin@p14.edu", password="Password!2026")
        self.tpo = User.objects.create_user(email="tpo@p14.edu", password="Password!2026")
        self.stu = User.objects.create_user(email="stu@p14.edu", password="Password!2026", full_name="Stu One")
        self.peer = User.objects.create_user(email="peer@p14.edu", password="Password!2026", full_name="Peer Two")
        self.rec = User.objects.create_user(email="rec@p14.edu", password="Password!2026")
        self.other_stu = User.objects.create_user(email="other@p14o.edu", password="Password!2026")

        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(institution=self.inst, user=self.admin, role=MembershipRole.UNIVERSITY_ADMIN)
            InstitutionMembership.objects.create(institution=self.inst, user=self.tpo, role=MembershipRole.TP_OFFICER)
            InstitutionMembership.objects.create(institution=self.inst, user=self.stu, role=MembershipRole.STUDENT)
            InstitutionMembership.objects.create(institution=self.inst, user=self.peer, role=MembershipRole.STUDENT)
            InstitutionMembership.objects.create(institution=self.inst, user=self.rec, role=MembershipRole.RECRUITER)
            self.prof = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu,
                enrollment_number="P14001",
                department="CSE",
                graduation_year=2027,
                cgpa="8.60",
                is_recruiter_visible=True,
            )
            self.peer_prof = StudentProfile.objects.create(
                institution=self.inst,
                user=self.peer,
                enrollment_number="P14002",
                department="CSE",
                graduation_year=2027,
                cgpa="8.10",
                is_recruiter_visible=False,
            )
        with db_tenant_context(self.inst_other.id):
            InstitutionMembership.objects.create(institution=self.inst_other, user=self.other_stu, role=MembershipRole.STUDENT)

    def test_phase14_evidence_quarantine_bypass_tamper_sha256_and_spoofing(self) -> None:
        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(MEDIA_ROOT=media_tmp, EVIDENCE_REQUIRE_LIVE_AV=False):
                self.client.force_authenticate(user=self.stu)

                # 1. Spoofed extension/MIME & empty upload & ZIP path traversal blocked
                for bad_name, bad_bytes, bad_mime in (
                    ("shell.pdf", b"MZ\x90\x00fake-pe", "application/pdf"),
                    ("xss.png", b"<!doctype html><script>alert(1)</script>", "image/png"),
                    ("empty.pdf", b"", "application/pdf"),
                ):
                    r = self.client.post(
                        f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                        {
                            "kind": "project",
                            "title": f"Bad {bad_name}",
                            "summary": "Adversarial spoof check.",
                            "attachment": SimpleUploadedFile(bad_name, bad_bytes, content_type=bad_mime),
                        },
                        format="multipart",
                    )
                    self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, bad_name)

                zbuf = io.BytesIO()
                with zipfile.ZipFile(zbuf, "w") as zf:
                    zf.writestr("../../outside.sh", "echo pwn")
                zr = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "project",
                        "title": "Zip Traversal",
                        "summary": "Adversarial traversal check.",
                        "attachment": SimpleUploadedFile("evil.zip", zbuf.getvalue(), content_type="application/zip"),
                    },
                    format="multipart",
                )
                self.assertEqual(zr.status_code, status.HTTP_400_BAD_REQUEST)

                # 2. Upload clean v1 PDF, then attempt PATCH quarantine bypass with EICAR payload
                up = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "certificate",
                        "title": "Clean Cert",
                        "summary": "Valid PDF certificate.",
                        "claimed_skills": "Python",
                        "attachment": SimpleUploadedFile("clean.pdf", b"%PDF-1.4\nValidCert\n%%EOF\n", content_type="application/pdf"),
                    },
                    format="multipart",
                )
                self.assertEqual(up.status_code, status.HTTP_201_CREATED)
                ev_id = up.data["id"]
                self.assertEqual(up.data["scan_status"], "clean")

                eicar_txt = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
                bypass = self.client.patch(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/",
                    {"attachment": SimpleUploadedFile("eicar.txt", eicar_txt, content_type="text/plain")},
                    format="multipart",
                )
                self.assertEqual(bypass.status_code, status.HTTP_200_OK)
                self.assertEqual(bypass.data["scan_status"], "quarantined")
                self.assertEqual(
                    self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/download/").status_code,
                    423,
                )
                self.assertEqual(
                    self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/signed-url/").status_code,
                    423,
                )
                self.client.force_authenticate(user=self.tpo)
                self.assertEqual(
                    self.client.post(
                        f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/verify/",
                        {"verification_status": "verified"},
                        format="json",
                    ).status_code,
                    status.HTTP_409_CONFLICT,
                )

                # 3. Clean artifact tampered on storage -> SHA-256 check blocks download, signed-url, AND TPO verify
                self.client.force_authenticate(user=self.stu)
                up2 = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "project",
                        "title": "Tamper Target",
                        "summary": "Will be modified out-of-band on storage.",
                        "claimed_skills": "Django",
                        "attachment": SimpleUploadedFile("orig.pdf", b"%PDF-1.4\nOriginalContent\n%%EOF\n", content_type="application/pdf"),
                    },
                    format="multipart",
                )
                self.assertEqual(up2.status_code, status.HTTP_201_CREATED)
                ev2_id = up2.data["id"]

                with db_tenant_context(self.inst.id):
                    art2 = EvidenceArtifact.objects.get(id=ev2_id)
                    with open(art2.attachment.path, "wb") as fh:
                        fh.write(b"%PDF-1.4\nTamperedBytes!\n%%EOF\n")

                # Peer & cross-tenant blocked
                self.client.force_authenticate(user=self.peer)
                self.assertEqual(
                    self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev2_id}/download/").status_code,
                    status.HTTP_403_FORBIDDEN,
                )
                self.client.force_authenticate(user=self.other_stu)
                self.assertEqual(
                    self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev2_id}/download/").status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                # Owner download & signed-url & TPO verify all fail 409 due to SHA-256 mismatch
                self.client.force_authenticate(user=self.stu)
                dl_tamper = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev2_id}/download/")
                self.assertEqual(dl_tamper.status_code, status.HTTP_409_CONFLICT)
                self.assertEqual(
                    self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev2_id}/signed-url/").status_code,
                    status.HTTP_409_CONFLICT,
                )
                self.client.force_authenticate(user=self.tpo)
                ver_tamper = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev2_id}/verify/",
                    {"verification_status": "verified"},
                    format="json",
                )
                self.assertEqual(ver_tamper.status_code, status.HTTP_409_CONFLICT)
                with db_tenant_context(self.inst.id):
                    self.assertTrue(
                        AuditEvent.objects.filter(
                            institution=self.inst, action="evidence.integrity_mismatch", entity_id=str(ev2_id)
                        ).exists()
                    )

    def test_phase14_placement_multi_offer_block_and_tpo_outcome_correction(self) -> None:
        with db_tenant_context(self.inst.id):
            d1 = PlacementDrive.objects.create(
                institution=self.inst, company_name="AlphaCo", role_title="SDE 1", min_cgpa="7.00", created_by=self.rec
            )
            d2 = PlacementDrive.objects.create(
                institution=self.inst, company_name="OmegaCo", role_title="SDE 2", min_cgpa="7.00", created_by=self.rec
            )
            low_drive = PlacementDrive.objects.create(
                institution=self.inst, company_name="HighBar", role_title="Principal", min_cgpa="9.50", created_by=self.rec
            )
            app1 = DriveApplication.objects.create(
                institution=self.inst,
                drive=d1,
                student=self.prof,
                user=self.stu,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            )
            app2 = DriveApplication.objects.create(
                institution=self.inst,
                drive=d2,
                student=self.prof,
                user=self.stu,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            )

        # Ineligible candidate rejected 400
        self.client.force_authenticate(user=self.stu)
        self.assertEqual(
            self.client.post(f"/api/v1/tenants/institutions/{self.inst.id}/placements/drives/{low_drive.id}/apply/").status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Recruiter creates Offer 1 & Offer 2 -> duplicate on app1 blocked (409)
        self.client.force_authenticate(user=self.rec)
        o1 = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/",
            {"application_id": str(app1.id), "compensation_lpa": "14 LPA"},
            format="json",
        )
        self.assertEqual(o1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/",
                {"application_id": str(app1.id), "compensation_lpa": "15 LPA"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        o2 = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/",
            {"application_id": str(app2.id), "compensation_lpa": "18 LPA"},
            format="json",
        )
        self.assertEqual(o2.status_code, status.HTTP_201_CREATED)

        # TPO releases both offers; Student cannot release offers
        self.client.force_authenticate(user=self.stu)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "approve_and_release"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.tpo)
        for oid in (o1.data["id"], o2.data["id"]):
            self.assertEqual(
                self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{oid}/action/",
                    {"action": "approve_and_release"},
                    format="json",
                ).status_code,
                status.HTTP_200_OK,
            )

        # Student accepts Offer 1 -> duplicate accept on Offer 1 OR accepting second Offer 2 blocked (409)
        self.client.force_authenticate(user=self.stu)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "accept"},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "accept"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o2.data['id']}/action/",
                {"action": "accept"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )

        # Recruiter cannot withdraw accepted offer; TPO without reason blocked; TPO WITH documented reason corrects outcome
        self.client.force_authenticate(user=self.rec)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "withdraw", "notes": "Cancel"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        self.client.force_authenticate(user=self.tpo)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "withdraw"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o1.data['id']}/action/",
                {"action": "withdraw", "notes": "Documented student withdrawal correction."},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

        # Student can now accept Offer 2 cleanly
        self.client.force_authenticate(user=self.stu)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/placements/offers/{o2.data['id']}/action/",
                {"action": "accept"},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_phase14_badge_system_113_catalog_and_rbac_invariants(self) -> None:
        with db_tenant_context(self.inst.id):
            ensure_badge_catalog(self.inst)
            defs = BadgeDefinition.objects.filter(institution=self.inst)
            self.assertEqual(defs.count(), 113)
            self.assertEqual(len(ALL_BADGE_SPECS), 113)
            self.assertEqual(defs.filter(is_core_22=True).count(), 22)
            first_def = defs.first()
            self.assertIsNotNone(first_def)

        # Student CANNOT evaluate/award badges to themselves or mutate definitions
        self.client.force_authenticate(user=self.stu)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst.id}/badges/evaluate/",
                {"student_id": str(self.prof.id)},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst.id}/badges/definitions/{first_def.id}/",
                {"name": "Self Hacked Badge"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Definitions returned cleanly for student; earned badges count == 0 initially
        stu_col = self.client.get(f"/api/v1/tenants/institutions/{self.inst.id}/badges/?scope=all")
        self.assertEqual(stu_col.status_code, status.HTTP_200_OK)
        self.assertEqual(len(stu_col.data["earned"]), 0)
        self.assertEqual(len(stu_col.data["locked"]), 113)

        # Real session cookie login + session revocation enforces immediate logout
        real_client = APIClient()
        login_res = real_client.post(
            "/api/v1/accounts/login/",
            {"email": "stu@p14.edu", "password": "Password!2026"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertEqual(real_client.get("/api/v1/accounts/me/").status_code, status.HTTP_200_OK)
        sess_list = real_client.get("/api/v1/accounts/sessions/")
        self.assertGreaterEqual(len(sess_list.data), 1)
        sid = sess_list.data[0]["id"]
        self.assertEqual(real_client.post(f"/api/v1/accounts/sessions/{sid}/revoke/").status_code, status.HTTP_200_OK)
        self.assertEqual(real_client.get("/api/v1/accounts/me/").status_code, status.HTTP_403_FORBIDDEN)


@tag("postgres_rls")
@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class Phase14ConcurrentOfferRaceTests(TransactionTestCase):
    """Proves PostgreSQL select_for_update prevents concurrent duplicate active PlacementOffer creation."""

    def test_concurrent_offer_creation_race_allows_exactly_one_offer(self) -> None:
        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL concurrency test.")

        inst = Institution.objects.create(name="P14 Conc Univ", slug="p14-conc", code="P14C")
        rec = User.objects.create_user(email="rec@p14c.edu", password="Password!2026")
        stu = User.objects.create_user(email="stu@p14c.edu", password="Password!2026")
        with db_tenant_context(inst.id):
            InstitutionMembership.objects.create(institution=inst, user=rec, role=MembershipRole.RECRUITER)
            InstitutionMembership.objects.create(institution=inst, user=stu, role=MembershipRole.STUDENT)
            prof = StudentProfile.objects.create(
                institution=inst,
                user=stu,
                enrollment_number="P14C01",
                department="CSE",
                graduation_year=2027,
                cgpa="8.50",
                is_recruiter_visible=True,
            )
            drive = PlacementDrive.objects.create(
                institution=inst, company_name="RaceCo", role_title="SDE", min_cgpa="7.00", created_by=rec
            )
            app = DriveApplication.objects.create(
                institution=inst,
                drive=drive,
                student=prof,
                user=stu,
                human_decision=DriveApplication.HumanDecision.APPROVED,
            )

        def _issue_offer(_idx: int) -> int:
            close_old_connections()
            try:
                c = APIClient()
                c.force_authenticate(user=rec)
                r = c.post(
                    f"/api/v1/tenants/institutions/{inst.id}/placements/offers/",
                    {"application_id": str(app.id), "compensation_lpa": "14 LPA"},
                    format="json",
                )
                return r.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(_issue_offer, [1, 2]))

        self.assertEqual(sorted(statuses), [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT])
        with db_tenant_context(inst.id):
            self.assertEqual(PlacementOffer.objects.filter(institution=inst, application=app).count(), 1)
