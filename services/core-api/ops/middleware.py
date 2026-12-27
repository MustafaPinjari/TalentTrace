"""Correlation ID, security headers (CSP/Permissions-Policy), and structured request logging."""

from __future__ import annotations

import json
import logging
import time
import uuid

from django.utils.deprecation import MiddlewareMixin

request_logger = logging.getLogger("talenttrace.http")


class CorrelationIdMiddleware(MiddlewareMixin):
    """Attaches per-request correlation ID, traceparent, and latency structured logging."""

    HEADER_IN = "HTTP_X_CORRELATION_ID"
    HEADER_OUT = "X-Correlation-ID"

    def process_request(self, request):
        incoming = (request.META.get(self.HEADER_IN) or "").strip()
        request.correlation_id = incoming[:64] if incoming else str(uuid.uuid4())
        request._tt_start_ns = time.monotonic_ns()
        incoming_tp = (request.META.get("HTTP_TRACEPARENT") or "").strip()
        if incoming_tp:
            request.traceparent = incoming_tp[:128]
        else:
            trace_id = uuid.uuid4().hex
            span_id = uuid.uuid4().hex[:16]
            request.traceparent = f"00-{trace_id}-{span_id}-01"

    def process_response(self, request, response):
        cid = getattr(request, "correlation_id", "")
        if cid:
            response[self.HEADER_OUT] = cid
        tp = getattr(request, "traceparent", "")
        if tp:
            response["traceparent"] = tp

        start_ns = getattr(request, "_tt_start_ns", None)
        duration_ms = round((time.monotonic_ns() - start_ns) / 1_000_000, 2) if start_ns else 0.0
        try:
            from ops.metrics import record_http_request

            record_http_request(request.path, response.status_code, duration_ms)
        except Exception:
            pass
        request_logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                    "correlation_id": cid,
                }
            )
        )
        return response


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Applies strict CSP, Permissions-Policy, and cross-origin isolation headers."""

    def process_response(self, request, response):
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'",
        )
        response.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.setdefault("X-Content-Type-Options", "nosniff")
        return response
