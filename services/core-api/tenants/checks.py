"""Django security checks validating Phase 9 production hardening invariants when DEBUG=False."""

from __future__ import annotations

from django.conf import settings
from django.core.checks import Error, Tags, Warning, register


@register(Tags.security, deploy=True)
def check_production_hardening(app_configs, **kwargs):
    issues = []
    if settings.DEBUG:
        return issues

    secret = (getattr(settings, "SECRET_KEY", "") or "").lower()
    if "insecure" in secret or "replace-in-local" in secret or len(secret) < 32:
        issues.append(
            Error(
                "DJANGO_SECRET_KEY is insecure or too short for production (DEBUG=False).",
                id="talenttrace.E001",
            )
        )

    if not getattr(settings, "SESSION_COOKIE_SECURE", False) or not getattr(settings, "CSRF_COOKIE_SECURE", False):
        issues.append(
            Error(
                "SESSION_COOKIE_SECURE and CSRF_COOKIE_SECURE must be True when DEBUG=False.",
                id="talenttrace.E002",
            )
        )

    if not getattr(settings, "TALENTTRACE_DISABLE_DEMO_LOGIN", False):
        issues.append(
            Warning(
                "TALENTTRACE_DISABLE_DEMO_LOGIN should be True when DEBUG=False.",
                id="talenttrace.W001",
            )
        )

    db_cfg = settings.DATABASES.get("default", {})
    if db_cfg.get("ENGINE", "").endswith("postgresql"):
        sslmode = (db_cfg.get("OPTIONS") or {}).get("sslmode", "")
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            issues.append(
                Warning(
                    "POSTGRES_SSLMODE should be require/verify-ca/verify-full in production.",
                    id="talenttrace.W002",
                )
            )
    return issues
