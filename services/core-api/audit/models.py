import hashlib
import json
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import connection, models, transaction

from tenants.models import Institution, TenantScopedModel


class AuditEventQuerySet(models.QuerySet):
    """Enforces append-only guarantees at the Django QuerySet layer."""

    def update(self, **kwargs):
        raise ValidationError("Audit events are append-only and cannot be bulk-updated.")

    def delete(self):
        raise ValidationError("Audit events are append-only and cannot be deleted.")


class AuditEventManager(models.Manager.from_queryset(AuditEventQuerySet)):
    """Custom manager preventing ORM bulk updates or deletions on audit records."""


class AuditEvent(TenantScopedModel):
    """Append-only, SHA-256 hash-chained audit ledger per institution."""

    class ActorType(models.TextChoices):
        USER = "user", "User"
        AGENT = "agent", "Agent"
        SYSTEM = "system", "System"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sequence_number = models.PositiveBigIntegerField(default=0)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_events",
    )
    actor_type = models.CharField(
        max_length=16,
        choices=ActorType.choices,
        default=ActorType.USER,
    )
    action = models.CharField(max_length=120)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=64)
    summary = models.CharField(max_length=255)
    payload = models.JSONField(default=dict, blank=True)
    prev_event_hash = models.CharField(max_length=64, blank=True)
    event_hash = models.CharField(max_length=64, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AuditEventManager()

    class Meta:
        db_table = "audit_event"
        ordering = ["-sequence_number", "-created_at"]
        indexes = [
            models.Index(
                fields=["institution", "-created_at"],
                name="idx_audit_inst_created",
            ),
            models.Index(
                fields=["institution", "sequence_number"],
                name="idx_audit_inst_seq",
            ),
        ]

    @staticmethod
    def compute_hash(
        *,
        institution_id: str,
        sequence_number: int = 0,
        actor_id: str,
        actor_type: str,
        action: str,
        entity_type: str,
        entity_id: str,
        summary: str,
        payload: dict,
        prev_event_hash: str,
    ) -> str:
        canonical = json.dumps(
            {
                "institution_id": institution_id,
                "sequence_number": sequence_number,
                "actor_id": actor_id,
                "actor_type": actor_type,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "summary": summary,
                "payload": payload,
                "prev_event_hash": prev_event_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @classmethod
    @transaction.atomic
    def record(
        cls,
        *,
        institution: Institution,
        action: str,
        entity_type: str,
        entity_id: str,
        summary: str,
        actor=None,
        actor_type: str = ActorType.USER,
        payload: dict | None = None,
    ) -> "AuditEvent":
        payload_data = payload or {}
        if connection.features.has_select_for_update:
            Institution.objects.select_for_update().filter(pk=institution.pk).exists()

        last_event = (
            cls.objects.filter(institution=institution)
            .order_by("-sequence_number", "-created_at", "-id")
            .first()
        )
        next_seq = (last_event.sequence_number + 1) if last_event else 1
        prev_hash = last_event.event_hash if last_event else "0" * 64
        digest = cls.compute_hash(
            institution_id=str(institution.id),
            sequence_number=next_seq,
            actor_id=str(actor.id) if actor else "",
            actor_type=actor_type,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            summary=summary,
            payload=payload_data,
            prev_event_hash=prev_hash,
        )
        return cls.objects.create(
            institution=institution,
            sequence_number=next_seq,
            actor=actor,
            actor_type=actor_type,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            summary=summary,
            payload=payload_data,
            prev_event_hash=prev_hash,
            event_hash=digest,
        )

    @classmethod
    def verify_chain(cls, institution_id) -> tuple[bool, int]:
        events = list(
            cls.objects.filter(institution_id=institution_id).order_by(
                "sequence_number", "created_at", "id"
            )
        )
        expected_prev = "0" * 64
        expected_seq = 1
        for event in events:
            if event.sequence_number != expected_seq:
                return False, len(events)
            if event.prev_event_hash != expected_prev:
                return False, len(events)
            recomputed = cls.compute_hash(
                institution_id=str(event.institution_id),
                sequence_number=event.sequence_number,
                actor_id=str(event.actor_id) if event.actor_id else "",
                actor_type=event.actor_type,
                action=event.action,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                summary=event.summary,
                payload=event.payload,
                prev_event_hash=event.prev_event_hash,
            )
            if event.event_hash != recomputed:
                return False, len(events)
            expected_prev = event.event_hash
            expected_seq += 1
        return True, len(events)

    def save(self, *args, **kwargs):
        if not self._state.adding and AuditEvent.objects.filter(pk=self.pk).exists():
            raise ValidationError("Audit events are append-only and immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Audit events are append-only and cannot be deleted.")

    def __str__(self) -> str:
        return f"[{self.sequence_number}:{self.action}] {self.entity_type}:{self.entity_id}"
