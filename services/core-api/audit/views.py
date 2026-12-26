from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import HasPermissionCode
from tenants.scoping import TenantScopedViewMixin

from .models import AuditEvent
from .serializers import AuditEventSerializer


class AuditLedgerResponseSerializer(serializers.Serializer):
    chain_valid = serializers.BooleanField()
    event_count = serializers.IntegerField()
    events = AuditEventSerializer(many=True)


class AuditEventListView(TenantScopedViewMixin, APIView):
    """Read-only hash-chained audit ledger scoped to the verified institution."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("audit.view")]
    serializer_class = AuditLedgerResponseSerializer

    @extend_schema(
        operation_id="v1_audit_events_list",
        responses=AuditLedgerResponseSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        events = AuditEvent.objects.filter(
            institution_id=membership.institution_id
        ).select_related("actor")[:100]
        chain_valid, total = AuditEvent.verify_chain(membership.institution_id)
        return Response(
            {
                "chain_valid": chain_valid,
                "event_count": total,
                "events": AuditEventSerializer(events, many=True).data,
            }
        )
