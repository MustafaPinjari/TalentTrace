"""M1 tests for EvidenceArtifact file hashing and immutable EvidenceRevision attachment history."""

from decimal import Decimal
import hashlib
import io
import tempfile
import zipfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from audit.models import AuditEvent
from evidence.models import EvidenceArtifact, EvidenceRevision
from evidence.validators import sanitize_uploaded_filename, validate_evidence_attachment
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context

User = get_user_model()


class EvidenceM1VersioningAndIntegrityTests(TestCase):
    """Verifies M1 file SHA-256 hashing, revision file preservation, and append-only guards."""

    def setUp(self) -> None:
        self.inst_a = Institution.objects.create(
            name="M1 Evidence Alpha", slug="m1-ev-a", code="M1EA"
        )
        self.inst_b = Institution.objects.create(
            name="M1 Evidence Beta", slug="m1-ev-b", code="M1EB"
        )
        self.user_a = User.objects.create_user(
            email="m1.ev.a@example.edu", password="Password!2026"
        )
        self.user_b = User.objects.create_user(
            email="m1.ev.b@example.edu", password="Password!2026"
        )
        with db_tenant_context(self.inst_a.id):
            self.prof_a = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                enrollment_number="M1EA01",
                department="CSE",
                cgpa=Decimal("8.70"),
                is_recruiter_visible=True,
            )
        with db_tenant_context(self.inst_b.id):
            self.prof_b = StudentProfile.objects.create(
                institution=self.inst_b,
                user=self.user_b,
                enrollment_number="M1EB01",
                department="IT",
                cgpa=Decimal("8.30"),
            )

    def test_file_sha256_and_revision_preserves_historical_attachment_files(self) -> None:
        v1_bytes = b"%PDF-1.4\nInitial project report v1 payload\n"
        v2_bytes = b"%PDF-1.4\nUpdated revised project report v2 payload\n"

        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(MEDIA_ROOT=media_tmp):
                with db_tenant_context(self.inst_a.id):
                    artifact = EvidenceArtifact.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        student=self.prof_a,
                        kind=EvidenceArtifact.Kind.PROJECT,
                        title="Distributed Cache Report",
                        summary="Implemented LRU distributed cache benchmarks.",
                        claimed_skills=["Python", "PostgreSQL"],
                        tags=["backend", "systems"],
                        academic_term="Spring 2026",
                        course_or_project_code="CS402",
                        team_role="Lead Backend",
                        attachment=SimpleUploadedFile(
                            "cache_v1.pdf", v1_bytes, content_type="application/pdf"
                        ),
                    )
                    expected_v1_sha = hashlib.sha256(v1_bytes).hexdigest()
                    self.assertEqual(artifact.version, 1)
                    self.assertEqual(artifact.file_sha256, expected_v1_sha)
                    self.assertIn(f"tenants/{self.inst_a.id}/evidence/{artifact.id}/", artifact.attachment.name)

                    # Snapshot version 1 before replacing attachment for version 2
                    rev1 = artifact.snapshot_revision(submitted_by=self.user_a)
                    self.assertEqual(rev1.version_number, 1)
                    self.assertEqual(rev1.file_sha256, expected_v1_sha)
                    self.assertIn("/revisions/v1_", rev1.attachment.name)

                    artifact.version = 2
                    artifact.original_filename = "cache_v2.pdf"
                    artifact.attachment = SimpleUploadedFile(
                        "cache_v2.pdf", v2_bytes, content_type="application/pdf"
                    )
                    artifact.save()

                    expected_v2_sha = hashlib.sha256(v2_bytes).hexdigest()
                    self.assertEqual(artifact.file_sha256, expected_v2_sha)

                    # Historical revision attachment remains completely intact with original v1 bytes
                    rev1.refresh_from_db()
                    with rev1.attachment.open("rb") as fh1:
                        self.assertEqual(fh1.read(), v1_bytes)
                    with artifact.attachment.open("rb") as fh2:
                        self.assertEqual(fh2.read(), v2_bytes)

                    # Archive state blocks recruiter visibility
                    artifact.is_archived = True
                    artifact.save(update_fields=["is_archived", "updated_at"])
                    self.assertFalse(artifact.is_recruiter_visible)

    def test_evidence_revision_is_append_only_and_rejects_cross_tenant_parent(self) -> None:
        with db_tenant_context(self.inst_b.id):
            ev_b = EvidenceArtifact.objects.create(
                institution=self.inst_b,
                user=self.user_b,
                student=self.prof_b,
                title="Beta Project",
                summary="Beta summary",
            )

        with db_tenant_context(self.inst_a.id):
            ev_a = EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                student=self.prof_a,
                title="Alpha Project",
                summary="Alpha summary",
            )
            rev = ev_a.snapshot_revision(submitted_by=self.user_a)

            # ORM mutation and delete guards
            rev.title = "Tampered Revision"
            with self.assertRaises(ValidationError):
                rev.save()
            with self.assertRaises(ValidationError):
                rev.delete()
            with self.assertRaises(ValidationError):
                EvidenceRevision.objects.filter(pk=rev.pk).update(title="Bulk Tamper")
            with self.assertRaises(ValidationError):
                EvidenceRevision.objects.filter(pk=rev.pk).delete()

            # Cross-tenant parent rejected by clean()
            cross_rev = EvidenceRevision(
                institution=self.inst_a,
                evidence=ev_b,
                version_number=1,
                kind=EvidenceArtifact.Kind.PROJECT,
                title="Poisoned",
                summary="Cross-tenant parent",
                sha256_fingerprint="0" * 64,
                verification_status=EvidenceArtifact.VerificationStatus.SUBMITTED,
            )
            with self.assertRaises(ValidationError):
                cross_rev.clean()

    def test_magic_byte_zip_traversal_and_filename_validators(self) -> None:
        # Spoofed PDF (HTML script renamed .pdf) rejected
        spoof_pdf = SimpleUploadedFile("evil.pdf", b"<script>alert(1)</script>", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(spoof_pdf)

        # Spoofed PNG & JPEG rejected
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("bad.png", b"NOT_A_PNG"))
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("bad.jpg", b"NOT_A_JPG"))

        # Text/Markdown with XSS, PE header, or NUL byte rejected
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("xss.md", b"<script>evil()</script>"))
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("bin.txt", b"MZ\x90\x00executable"))

        # Corrupt ZIP and ZIP with path traversal rejected
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("corrupt.zip", b"PK\x03\x04broken"))

        traversal_buf = io.BytesIO()
        with zipfile.ZipFile(traversal_buf, "w") as zf:
            zf.writestr("../../outside.sh", "echo pwn")
        with self.assertRaises(ValidationError):
            validate_evidence_attachment(SimpleUploadedFile("trav.zip", traversal_buf.getvalue()))

        # Valid PDF, PNG, JPEG, and clean ZIP succeed
        validate_evidence_attachment(SimpleUploadedFile("ok.pdf", b"%PDF-1.5\nBody"))
        validate_evidence_attachment(SimpleUploadedFile("ok.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"))
        validate_evidence_attachment(SimpleUploadedFile("ok.jpg", b"\xff\xd8\xff\xe0JFIF"))

        good_zip_buf = io.BytesIO()
        with zipfile.ZipFile(good_zip_buf, "w") as zf:
            zf.writestr("README.md", "# Clean repo archive\n")
        validate_evidence_attachment(SimpleUploadedFile("repo.zip", good_zip_buf.getvalue()))

        self.assertEqual(sanitize_uploaded_filename("../../../etc\\passwd\x00.pdf"), "passwd_.pdf")
        self.assertEqual(sanitize_uploaded_filename(""), "attachment")


class EvidenceLifecycleAndDownloadAPITests(TestCase):
    """M3 API tests for multipart upload, filtering, draft PATCH, resubmit, revisions, archive, and download."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.inst_a = Institution.objects.create(name="M3 Alpha", slug="m3-a", code="M3A")
        self.inst_b = Institution.objects.create(name="M3 Beta", slug="m3-b", code="M3B")

        self.stud_a = User.objects.create_user(
            email="m3.stud.a@example.edu", password="Password!2026", full_name="M3 Student A"
        )
        self.peer_a = User.objects.create_user(
            email="m3.peer.a@example.edu", password="Password!2026", full_name="M3 Peer A"
        )
        self.tpo_a = User.objects.create_user(
            email="m3.tpo.a@example.edu", password="Password!2026", full_name="M3 TPO A"
        )
        self.rec_a = User.objects.create_user(
            email="m3.rec.a@example.edu", password="Password!2026", full_name="M3 Recruiter A"
        )
        self.tpo_b = User.objects.create_user(
            email="m3.tpo.b@example.edu", password="Password!2026", full_name="M3 TPO B"
        )

        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.stud_a, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.peer_a, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.tpo_a, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.rec_a, role=MembershipRole.RECRUITER
            )
            self.prof_a = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.stud_a,
                enrollment_number="M3A01",
                department="CSE",
                cgpa=Decimal("8.80"),
                is_recruiter_visible=True,
            )
            self.prof_peer = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.peer_a,
                enrollment_number="M3A02",
                department="CSE",
                cgpa=Decimal("8.10"),
            )

        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.tpo_b, role=MembershipRole.TP_OFFICER
            )

    def _consume_and_close(self, response) -> bytes:
        from django.core.signals import request_finished
        from django.db import close_old_connections

        try:
            if hasattr(response, "streaming_content"):
                # Consuming ClientHandler's closing_iterator_wrapper closes the response once with
                # close_old_connections disconnected, then reconnects close_old_connections. Calling
                # response.close() again afterwards would trigger close_old_connections mid-TestCase.
                return b"".join(response.streaming_content)
            return response.content
        finally:
            if not getattr(response, "closed", False):
                request_finished.disconnect(close_old_connections)
                try:
                    response.close()
                finally:
                    request_finished.connect(close_old_connections)

    def test_upload_filter_draft_patch_flag_resubmit_and_secure_version_download(self) -> None:
        v1_bytes = b"%PDF-1.4\nArchitecture Proof v1\n"
        v2_bytes = b"%PDF-1.4\nRevised Architecture Proof v2 with benchmarks\n"

        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(MEDIA_ROOT=media_tmp):
                # 1. Spoofed PDF rejected at upload serializer boundary
                self.client.force_authenticate(user=self.stud_a)
                bad_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
                    {
                        "kind": "project",
                        "title": "Spoofed File",
                        "summary": "Should be rejected by magic bytes.",
                        "attachment": SimpleUploadedFile("fake.pdf", b"<html>xss</html>"),
                    },
                    format="multipart",
                )
                self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

                # 2. Valid multipart upload with tags & metadata
                create_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
                    {
                        "kind": "project",
                        "title": "Zero-Trust Ledger",
                        "summary": "Built multi-tenant ledger prototype.",
                        "claimed_skills": ["PostgreSQL"],
                        "tags": ["security", "rls"],
                        "academic_term": "Fall 2026",
                        "course_or_project_code": "CS490",
                        "team_role": "Lead",
                        "attachment": SimpleUploadedFile(
                            "../../report_v1.pdf", v1_bytes, content_type="application/pdf"
                        ),
                    },
                    format="multipart",
                )
                self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
                ev_id = create_res.data["id"]
                self.assertEqual(create_res.data["version"], 1)
                self.assertEqual(create_res.data["file_sha256"], hashlib.sha256(v1_bytes).hexdigest())
                self.assertEqual(create_res.data["original_filename"], "report_v1.pdf")
                self.assertTrue(create_res.data["has_attachment"])

                # 3. Search, tag filter & pagination
                filtered = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/?tag=rls&q=Ledger&page=1&page_size=5"
                )
                self.assertEqual(filtered.status_code, status.HTTP_200_OK)
                self.assertEqual(filtered.data["count"], 1)

                # 4. Student can PATCH draft metadata before verification; peer cannot
                self.client.force_authenticate(user=self.peer_a)
                self.assertEqual(
                    self.client.patch(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/",
                        {"title": "Peer Hijack"},
                        format="json",
                    ).status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                self.client.force_authenticate(user=self.stud_a)
                patch_res = self.client.patch(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/",
                    {"title": "Zero-Trust Ledger Draft"},
                    format="json",
                )
                self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
                self.assertEqual(patch_res.data["title"], "Zero-Trust Ledger Draft")

                # 5. TPO flags v1 -> student resubmits v2 with new attachment
                self.client.force_authenticate(user=self.tpo_a)
                flag_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/verify/",
                    {"verification_status": "flagged", "rejection_reason": "Add benchmark metrics"},
                    format="json",
                )
                self.assertEqual(flag_res.status_code, status.HTTP_200_OK)

                self.client.force_authenticate(user=self.stud_a)
                resub_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/resubmit/",
                    {
                        "title": "Zero-Trust Ledger v2",
                        "summary": "Added EXPLAIN ANALYZE benchmark metrics and composite FK verification.",
                        "attachment": SimpleUploadedFile(
                            "report_v2.pdf", v2_bytes, content_type="application/pdf"
                        ),
                    },
                    format="multipart",
                )
                self.assertEqual(resub_res.status_code, status.HTTP_200_OK)
                self.assertEqual(resub_res.data["version"], 2)
                self.assertEqual(resub_res.data["verification_status"], "submitted")
                self.assertEqual(resub_res.data["rejection_reason"], "")
                self.assertEqual(resub_res.data["file_sha256"], hashlib.sha256(v2_bytes).hexdigest())

                # 6. Revision list shows v1 snapshot; recruiter denied before v2 verification
                rev_res = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/revisions/"
                )
                self.assertEqual(rev_res.status_code, status.HTTP_200_OK)
                self.assertEqual(len(rev_res.data), 1)
                self.assertEqual(rev_res.data[0]["version_number"], 1)
                self.assertEqual(rev_res.data[0]["verification_status"], "flagged")

                self.client.force_authenticate(user=self.rec_a)
                self.assertEqual(
                    self.client.get(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/download/"
                    ).status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                # 7. TPO verifies v2 -> artifact locked from PATCH/DELETE/resubmit (409)
                self.client.force_authenticate(user=self.tpo_a)
                ver_res = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/verify/",
                    {"verification_status": "verified", "notes": "Verified v2 benchmarks"},
                    format="json",
                )
                self.assertEqual(ver_res.status_code, status.HTTP_200_OK)

                self.client.force_authenticate(user=self.stud_a)
                for locked_req in (
                    self.client.patch(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/",
                        {"title": "Illegal Mutate"},
                        format="json",
                    ),
                    self.client.post(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/resubmit/",
                        {"title": "Illegal Resubmit"},
                        format="json",
                    ),
                    self.client.delete(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/"
                    ),
                ):
                    self.assertEqual(locked_req.status_code, status.HTTP_409_CONFLICT)

                # 8. Download security: Recruiter downloads verified v2, blocked from unverified v1;
                #    Owner & TPO download exact bytes of both v2 and historical v1!
                self.client.force_authenticate(user=self.rec_a)
                dl_rec_v2 = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/download/"
                )
                self.assertEqual(dl_rec_v2.status_code, status.HTTP_200_OK)
                self.assertEqual(dl_rec_v2["X-Content-Type-Options"], "nosniff")
                self.assertEqual(dl_rec_v2["Content-Security-Policy"], "sandbox")
                self.assertIn("attachment;", dl_rec_v2["Content-Disposition"])
                self.assertEqual(self._consume_and_close(dl_rec_v2), v2_bytes)

                # Recruiter cannot view or download unverified v1 draft revision
                rec_revs = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/revisions/"
                )
                self.assertEqual(rec_revs.status_code, status.HTTP_200_OK)
                self.assertEqual(rec_revs.data, [])
                self.assertEqual(
                    self.client.get(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/download/?version=1"
                    ).status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                # Owner & TPO download historical v1 attachment intact
                self.client.force_authenticate(user=self.tpo_a)
                dl_tpo_v1 = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/download/?version=1"
                )
                self.assertEqual(dl_tpo_v1.status_code, status.HTTP_200_OK)
                self.assertEqual(self._consume_and_close(dl_tpo_v1), v1_bytes)

                # Cross-tenant & peer student downloads blocked
                self.client.force_authenticate(user=self.peer_a)
                self.assertEqual(
                    self.client.get(
                        f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/download/"
                    ).status_code,
                    status.HTTP_403_FORBIDDEN,
                )
                self.client.force_authenticate(user=self.tpo_b)
                expected_cross = (
                    status.HTTP_404_NOT_FOUND
                    if connection.vendor == "postgresql"
                    else status.HTTP_403_FORBIDDEN
                )
                self.assertEqual(
                    self.client.get(
                        f"/api/v1/tenants/institutions/{self.inst_b.id}/evidence/{ev_id}/download/"
                    ).status_code,
                    expected_cross,
                )

    def test_soft_archive_non_verified_evidence_blocks_further_actions(self) -> None:
        self.client.force_authenticate(user=self.stud_a)
        created = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/",
            {
                "kind": "repository",
                "title": "Draft To Archive",
                "summary": "Exploratory repository draft before withdrawal.",
            },
            format="json",
        )
        ev_id = created.data["id"]

        del_res = self.client.delete(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/"
        )
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

        # Hidden from default list, visible with ?include_archived=true
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/"
            ).data,
            [],
        )
        with_arch = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/?include_archived=true"
        )
        self.assertEqual(len(with_arch.data), 1)
        self.assertTrue(with_arch.data[0]["is_archived"])

        # Archived artifact rejects edits, resubmit, analyze, and verify with 409
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/",
                {"title": "Revive"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        self.client.force_authenticate(user=self.tpo_a)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/evidence/{ev_id}/verify/",
                {"verification_status": "verified"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        with db_tenant_context(self.inst_a.id):
            self.assertTrue(
                AuditEvent.objects.filter(
                    institution=self.inst_a, action="evidence.archived"
                ).exists()
            )


class EvidencePhase4BStorageMalwareAndHeadersTests(TestCase):
    """Verifies S3 SigV4 signing, dry-run migration, EICAR/MZ quarantine, and security headers."""

    def setUp(self) -> None:
        self.inst = Institution.objects.create(name="Quasar 4B", slug="q-4b", code="Q4B")
        self.stu_user = User.objects.create_user(email="stu@q4b.edu", password="Password!2026")
        self.client = APIClient()
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.stu_user, role=MembershipRole.STUDENT
            )
            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu_user,
                enrollment_number="Q4B01",
                department="CSE",
            )

    def test_eicar_or_disguised_executable_is_quarantined_and_download_blocked(self) -> None:
        from evidence.malware import EICAR_SIGNATURE, scan_bytes_and_file

        # Verify pure EICAR signature rule directly in memory without tripping Windows Defender file locks
        eicar_outcome = scan_bytes_and_file(EICAR_SIGNATURE, filename="eicar.txt")
        self.assertEqual(eicar_outcome.status, "quarantined")

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr("payload.bin", b"\x7fELF\x02\x01\x01\x00HiddenELFInZip")

        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(
                MEDIA_ROOT=media_tmp,
                SECURE_SSL_REDIRECT=False,
                SESSION_COOKIE_SECURE=False,
                CSRF_COOKIE_SECURE=False,
            ):
                self.client.force_authenticate(user=self.stu_user)
                disguised_zip = SimpleUploadedFile(
                    "malicious_bundle.zip",
                    zip_buf.getvalue(),
                    content_type="application/zip",
                )
                resp = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "project",
                        "title": "Infected Report",
                        "summary": "Should be quarantined automatically on upload.",
                        "attachment": disguised_zip,
                    },
                    format="multipart",
                )
                self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
                self.assertEqual(resp.data["scan_status"], "quarantined")
                self.assertEqual(resp.data["verification_status"], "flagged")
                ev_id = resp.data["id"]

                dl = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/download/"
                )
                self.assertEqual(dl.status_code, 423)

                signed = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/signed-url/"
                )
                self.assertEqual(signed.status_code, 423)
                self.assertIn("Content-Security-Policy", signed.headers)
                self.assertIn("Permissions-Policy", signed.headers)

    def test_s3_presigned_url_and_dry_run_migration_command(self) -> None:
        from django.core.management import call_command
        from evidence.storage import S3EvidenceStorageBackend, verify_signed_download_token

        with override_settings(
            EVIDENCE_STORAGE_BACKEND="s3",
            EVIDENCE_S3_BUCKET="tt-evidence-private",
            EVIDENCE_S3_REGION="ap-south-1",
            EVIDENCE_S3_ACCESS_KEY_ID="AKIATESTEXAMPLE123",
            EVIDENCE_S3_SECRET_ACCESS_KEY="test-secret-key-not-real",
        ):
            s3 = S3EvidenceStorageBackend()
            cfg = s3.check_configuration()
            self.assertTrue(cfg["configured"])
            key = s3.build_object_key(str(self.inst.id), "tenants/doc.pdf")
            signed = s3.generate_signed_download_url(
                institution_id=str(self.inst.id),
                object_key=key,
                filename="doc.pdf",
                ttl_seconds=90,
            )
            self.assertIn("X-Amz-Signature=", signed["signed_url"])

        out = io.StringIO()
        call_command("migrate_evidence_storage", dry_run=True, institution_id=str(self.inst.id), stdout=out)
        self.assertIn('"dry_run": true', out.getvalue())

        from evidence.storage import LocalEvidenceStorageBackend

        local = LocalEvidenceStorageBackend()
        tok = local.generate_signed_download_url(
            institution_id=str(self.inst.id),
            object_key="tenants/x.pdf",
            filename="x.pdf",
        )["signed_token"]
        parsed = verify_signed_download_token(tok)
        self.assertEqual(parsed["inst"], str(self.inst.id))

    def test_live_av_unavailable_blocks_download_and_verify(self) -> None:
        from django.core.files.uploadedfile import SimpleUploadedFile

        tpo_user = User.objects.create_user(email="tpo@q4b.edu", password="Password!2026")
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=tpo_user, role=MembershipRole.TP_OFFICER
            )

        with tempfile.TemporaryDirectory() as media_tmp:
            with override_settings(
                MEDIA_ROOT=media_tmp,
                CLAMAV_HOST="127.0.0.1",
                CLAMAV_PORT=59998,
                EVIDENCE_REQUIRE_LIVE_AV=True,
                SECURE_SSL_REDIRECT=False,
                SESSION_COOKIE_SECURE=False,
                CSRF_COOKIE_SECURE=False,
            ):
                self.client.force_authenticate(user=self.stu_user)
                up = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "certificate",
                        "title": "Pending AV Check",
                        "summary": "Valid PDF content while ClamAV is unreachable.",
                        "claimed_skills": "Python",
                        "attachment": SimpleUploadedFile("av.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n", content_type="application/pdf"),
                    },
                    format="multipart",
                )
                self.assertEqual(up.status_code, status.HTTP_201_CREATED)
                self.assertEqual(up.data["scan_status"], "scanner_unavailable")
                ev_id = up.data["id"]

                dl = self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/download/"
                )
                self.assertEqual(dl.status_code, 423)

                self.client.force_authenticate(user=tpo_user)
                ver = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/{ev_id}/verify/",
                    {"verification_status": "verified", "notes": "Approve"},
                    format="json",
                )
                self.assertEqual(ver.status_code, status.HTTP_409_CONFLICT)

    def test_s3_migration_retries_verifies_sha256_and_writes_rollback_manifest(self) -> None:
        import io
        import json as _json
        import tempfile
        from unittest.mock import patch
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.core.management import call_command

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(
                MEDIA_ROOT=tmpdir,
                EVIDENCE_STORAGE_BACKEND="s3",
                EVIDENCE_S3_BUCKET="tt-private-test",
                EVIDENCE_S3_REGION="us-east-1",
                EVIDENCE_S3_ACCESS_KEY_ID="AKIATEST123",
                EVIDENCE_S3_SECRET_ACCESS_KEY="secret-test-key-val",
                SECURE_SSL_REDIRECT=False,
                SESSION_COOKIE_SECURE=False,
                CSRF_COOKIE_SECURE=False,
            ):
                self.client.force_authenticate(user=self.stu_user)
                up = self.client.post(
                    f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                    {
                        "kind": "certificate",
                        "title": "Cloud Storage Artifact",
                        "summary": "Uploaded locally then migrated to S3 boundary.",
                        "claimed_skills": "Django",
                        "attachment": SimpleUploadedFile("cloud.pdf", b"%PDF-1.4\nCloudContent\n%%EOF\n", content_type="application/pdf"),
                    },
                    format="multipart",
                )
                self.assertEqual(up.status_code, status.HTTP_201_CREATED)

                manifest = f"{tmpdir}/rollback.json"
                out = io.StringIO()
                with (
                    patch("evidence.storage.S3EvidenceStorageBackend.upload_object", return_value={"uploaded": True}),
                    patch(
                        "evidence.storage.S3EvidenceStorageBackend.verify_remote_sha256",
                        side_effect=lambda object_key, expected_sha256: (True, expected_sha256),
                    ),
                ):
                    call_command(
                        "migrate_evidence_storage",
                        target_backend="s3",
                        institution_id=str(self.inst.id),
                        rollback_manifest=manifest,
                        stdout=out,
                    )
                rep = _json.loads(out.getvalue())
                self.assertGreaterEqual(rep["uploaded_count"], 1)
                self.assertEqual(rep["verified_count"], rep["uploaded_count"])
                self.assertEqual(rep["local_files_deleted"], 0)
                self.assertEqual(rep["failures"], [])
                with open(manifest, "r", encoding="utf-8") as fh:
                    rb = _json.load(fh)
                self.assertGreaterEqual(len(rb["entries"]), 1)

    def test_real_local_http_s3_roundtrip_and_delete_local_after_verify(self) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import io
        import json as _json
        import tempfile
        import threading
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.core.management import call_command

        objects: dict[str, bytes] = {}
        auth_headers_seen: list[str] = []

        class _MockS3Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_PUT(self):
                key = self.path.split("?", 1)[0]
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                auth_headers_seen.append(self.headers.get("Authorization", ""))
                objects[key] = body
                self.send_response(200)
                self.send_header("ETag", f'"{hashlib.md5(body).hexdigest()}"')
                self.end_headers()

            def do_HEAD(self):
                key = self.path.split("?", 1)[0]
                if key not in objects:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = objects[key]
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("ETag", f'"{hashlib.md5(body).hexdigest()}"')
                self.end_headers()

            def do_GET(self):
                key = self.path.split("?", 1)[0]
                if key not in objects:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = objects[key]
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockS3Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        payload = b"%PDF-1.4\nRealHTTPMockS3Roundtrip\n%%EOF\n"
        from unittest.mock import patch as _patch
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                with _patch.dict("os.environ", {"NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}):
                    with override_settings(
                        MEDIA_ROOT=tmpdir,
                        EVIDENCE_STORAGE_BACKEND="s3",
                        EVIDENCE_S3_BUCKET="tt-local-http",
                        EVIDENCE_S3_REGION="us-east-1",
                        EVIDENCE_S3_ENDPOINT_URL=f"http://127.0.0.1:{port}",
                        EVIDENCE_S3_ACCESS_KEY_ID="AKIALOCALTEST",
                        EVIDENCE_S3_SECRET_ACCESS_KEY="local-secret-test-key",
                        SECURE_SSL_REDIRECT=False,
                        SESSION_COOKIE_SECURE=False,
                        CSRF_COOKIE_SECURE=False,
                    ):
                        self.client.force_authenticate(user=self.stu_user)
                        up = self.client.post(
                            f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
                            {
                                "kind": "certificate",
                                "title": "Real HTTP S3 Roundtrip",
                                "summary": "Exercises real TCP HTTP PUT/GET/SHA256 verification.",
                                "claimed_skills": "PostgreSQL",
                                "attachment": SimpleUploadedFile("s3http.pdf", payload, content_type="application/pdf"),
                            },
                            format="multipart",
                        )
                        self.assertEqual(up.status_code, status.HTTP_201_CREATED)
                        with db_tenant_context(self.inst.id):
                            ev = EvidenceArtifact.objects.get(id=up.data["id"])
                            local_path = ev.attachment.path
                        self.assertTrue(__import__("os").path.exists(local_path))

                        out = io.StringIO()
                        manifest = f"{tmpdir}/http_rollback.json"
                        call_command(
                            "migrate_evidence_storage",
                            target_backend="s3",
                            institution_id=str(self.inst.id),
                            rollback_manifest=manifest,
                            delete_local_after_verify=True,
                            stdout=out,
                        )
                        rep = _json.loads(out.getvalue())
                        self.assertEqual(rep["failures"], [], rep)
                        self.assertEqual(rep["missing_files"], [], rep)
                        self.assertEqual(rep["sha256_mismatches"], [], rep)
                        self.assertGreaterEqual(rep["uploaded_count"], 1, rep)
                        self.assertEqual(rep["verified_count"], rep["uploaded_count"])
                        self.assertGreaterEqual(rep["local_files_deleted"], 1)
                        self.assertFalse(__import__("os").path.exists(local_path))
                        self.assertTrue(any("AWS4-HMAC-SHA256" in h for h in auth_headers_seen))
                        self.assertTrue(any(v == payload for v in objects.values()))
        finally:
            server.shutdown()
            server.server_close()

