from django.contrib.auth import get_user_model
from django.test import TestCase

from audit.models import AuditEvent
from tenants.models import Institution

User = get_user_model()


class AuditHashChainTests(TestCase):
    def test_audit_hash_chain_detects_tampering(self) -> None:
        inst = Institution.objects.create(name="Audit U", slug="audit-u", code="AUD")
        user = User.objects.create_user(email="auditor@test.edu", password="Password!2026")

        e1 = AuditEvent.record(
            institution=inst,
            actor=user,
            action="test.first",
            entity_type="Test",
            entity_id="1",
            summary="First event",
        )
        e2 = AuditEvent.record(
            institution=inst,
            actor=user,
            action="test.second",
            entity_type="Test",
            entity_id="2",
            summary="Second event",
        )

        self.assertEqual(e2.prev_event_hash, e1.event_hash)
        valid, count = AuditEvent.verify_chain(inst.id)
        self.assertTrue(valid)
        self.assertEqual(count, 2)

        # Simulate retrospective DB tampering
        AuditEvent.objects.filter(id=e1.id).update(summary="Tampered summary")
        valid_after, _ = AuditEvent.verify_chain(inst.id)
        self.assertFalse(valid_after)
