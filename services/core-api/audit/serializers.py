from rest_framework import serializers

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default="")

    class Meta:
        model = AuditEvent
        fields = (
            "id",
            "sequence_number",
            "institution",
            "actor",
            "actor_email",
            "actor_type",
            "action",
            "entity_type",
            "entity_id",
            "summary",
            "payload",
            "prev_event_hash",
            "event_hash",
            "created_at",
        )
        read_only_fields = fields
