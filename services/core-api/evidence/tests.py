"""M1 tests for EvidenceArtifact file hashing and immutable EvidenceRevision attachment history."""

from decimal import Decimal
import hashlib
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from evidence.models import EvidenceArtifact, EvidenceRevision
from students.models import StudentProfile
from tenants.models import Institution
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
