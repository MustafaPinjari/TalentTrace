"""Correlation ID and operational request context middleware."""

from __future__ import annotations

import uuid

from django.utils.deprecation import MiddlewareMixin


class CorrelationIdMiddleware(MiddlewareMixin):
    """Attaches a per-request correlation ID header for cross-service tracing."""

    HEADER_IN = "HTTP_X_CORRELATION_ID"
    HEADER_OUT = "X-Correlation-ID"

    def process_request(self, request):
        incoming = (request.META.get(self.HEADER_IN) or "").strip()
        request.correlation_id = incoming[:64] if incoming else str(uuid.uuid4())

    def process_response(self, request, response):
        cid = getattr(request, "correlation_id", "")
        if cid:
            response[self.HEADER_OUT] = cid
        return response
