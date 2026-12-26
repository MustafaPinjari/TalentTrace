from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, connection, transaction
from django.test import TestCase

from audit.models import AuditEvent
from tenants.models import Institution
from tenants.rls import db_tenant_context

User = get_user_model()


class AuditHashChainTests(TestCase):
    def test_audit_hash_chain_orm_immutability_and_sql_tamper_detection(self) -> None:
        inst = Institution.objects.create(name="Audit U", slug="audit-u", code="AUD")
        user = User.objects.create_user(email="auditor@test.edu", password="Password!2026")

        with db_tenant_context(inst.id):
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

            self.assertEqual(e1.sequence_number, 1)
            self.assertEqual(e2.sequence_number, 2)
            self.assertEqual(e2.prev_event_hash, e1.event_hash)
            valid, count = AuditEvent.verify_chain(inst.id)
            self.assertTrue(valid)
            self.assertEqual(count, 2)

            # ORM instance save/delete and QuerySet update/delete are all blocked
            e1.summary = "ORM tamper"
            with self.assertRaises(ValidationError):
                e1.save()
            with self.assertRaises(ValidationError):
                e1.delete()
            with self.assertRaises(ValidationError):
                AuditEvent.objects.filter(id=e1.id).update(summary="Bulk tamper")
            with self.assertRaises(ValidationError):
                AuditEvent.objects.filter(id=e1.id).delete()

            if connection.vendor == "postgresql":
                # PostgreSQL BEFORE UPDATE/DELETE trigger rejects direct SQL tampering outright
                with self.assertRaises(DatabaseError):
                    with transaction.atomic():
                        with connection.cursor() as cursor:
                            cursor.execute(
                                "UPDATE audit_event SET summary = %s WHERE id = %s",
                                ["Tampered via SQL", str(e1.id)],
                            )
            else:
                # SQLite raw SQL mutation bypassing ORM is detected by verify_chain()
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE audit_event SET summary = %s WHERE id = %s",
                        ["Tampered via SQL", str(e1.id).replace("-", "")],
                    )
                    if cursor.rowcount == 0:
                        cursor.execute(
                            "UPDATE audit_event SET summary = %s WHERE id = %s",
                            ["Tampered via SQL", str(e1.id)],
                        )

                valid_after, _ = AuditEvent.verify_chain(inst.id)
                self.assertFalse(valid_after)
