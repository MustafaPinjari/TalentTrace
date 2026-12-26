"""Synchronize or verify the PostgreSQL HMAC-SHA256 RLS context signing key."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import uuid

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from tenants.rls import clear_db_rls_context

_PLACEHOLDER_PATTERNS = (
    re.compile(r"^<.*>$"),
    re.compile(r"(changeme|replace-with|placeholder|django-insecure)", re.IGNORECASE),
)


def validate_signing_key_format(raw_key: str) -> str:
    """Validate entropy/format without exposing the secret in error messages."""
    if not isinstance(raw_key, str):
        raise CommandError("Signing key must be a string.")
    key = raw_key.strip()
    if key != raw_key:
        raise CommandError("Signing key must not contain leading or trailing whitespace.")
    if len(key) < 32:
        raise CommandError("Signing key must be at least 32 characters long.")
    if len(set(key)) < 8:
        raise CommandError("Signing key lacks sufficient character diversity.")
    for pattern in _PLACEHOLDER_PATTERNS:
        if pattern.search(key):
            raise CommandError("Signing key matches a forbidden placeholder pattern.")
    return key


def signing_key_fingerprint(key: str) -> str:
    """Return a non-secret 12-hex-char SHA-256 identifier for audit/log output."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


class Command(BaseCommand):
    help = (
        "Provision, rotate, or verify the PostgreSQL rls_internal.context_keys HMAC secret "
        "without ever printing or logging secret key material."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--key",
            default=None,
            help="Explicit new signing key to provision/rotate (must also match runtime TALENTTRACE_RLS_SIGNING_KEY).",
        )
        parser.add_argument(
            "--verify-only",
            action="store_true",
            help="Verify active DB/Django HMAC synchronization and runtime ACL denial without modifying context_keys.",
        )
        parser.add_argument(
            "--require-explicit-env",
            action="store_true",
            help="Fail unless TALENTTRACE_RLS_SIGNING_KEY is explicitly set in environment (recommended in staging/production).",
        )
        parser.add_argument(
            "--check-runtime-role",
            default="talenttrace_app",
            help="PostgreSQL role name to verify is denied access to rls_internal.context_keys (default: talenttrace_app).",
        )

    def _resolve_key(self, options) -> str:
        explicit_cli_key = options.get("key")
        env_key = os.environ.get("TALENTTRACE_RLS_SIGNING_KEY", "")

        if explicit_cli_key is not None:
            return validate_signing_key_format(explicit_cli_key)

        if (options.get("require_explicit_env") or not settings.DEBUG) and not env_key:
            raise CommandError(
                "TALENTTRACE_RLS_SIGNING_KEY environment variable is required when "
                "--require-explicit-env is set or DEBUG=False."
            )

        return validate_signing_key_format(getattr(settings, "RLS_CONTEXT_SIGNING_KEY", ""))

    def _verify_runtime_isolation(self, cursor, runtime_role: str) -> str:
        cursor.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s",
            [runtime_role],
        )
        if cursor.fetchone() is None:
            return f"role '{runtime_role}' not present yet (skipping runtime table-ACL probe)"

        cursor.execute(
            """
            SELECT
                has_schema_privilege(%s, 'rls_internal', 'USAGE'),
                has_table_privilege(%s, 'rls_internal.context_keys', 'SELECT'),
                has_table_privilege(%s, 'rls_internal.context_keys', 'INSERT'),
                has_table_privilege(%s, 'rls_internal.context_keys', 'UPDATE'),
                has_table_privilege(%s, 'rls_internal.context_keys', 'DELETE')
            """,
            [runtime_role] * 5,
        )
        privs = cursor.fetchone()
        if any(privs):
            raise CommandError(
                f"Security violation: runtime role '{runtime_role}' holds privileges on rls_internal.context_keys."
            )
        return f"runtime role '{runtime_role}' verified denied on rls_internal.context_keys"

    def _verify_hmac_roundtrip(self, cursor, candidate_key: str) -> None:
        # Test HMAC synchronization using a temporary savepoint and candidate key without exposing secret.
        test_tenant = str(uuid.uuid4())
        test_uid = str(uuid.uuid4())
        test_email = "rls.sync.probe@internal.invalid"

        cursor.execute(
            "SELECT pg_backend_pid(), "
            "to_char(transaction_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"')"
        )
        backend_pid, tx_timestamp = cursor.fetchone()

        canonical = f"{test_tenant}|{test_uid}|{test_email}|{backend_pid}|{tx_timestamp}"
        signature = hmac.new(
            candidate_key.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        try:
            with transaction.atomic():
                cursor.execute(
                    "SELECT talenttrace_bind_rls_context(%s::uuid, %s::uuid, %s, %s)",
                    [test_tenant, test_uid, test_email, signature],
                )
                cursor.execute("SELECT COALESCE(talenttrace_current_tenant_id()::text, '')")
                bound = cursor.fetchone()[0]
                if bound != test_tenant:
                    raise CommandError("PostgreSQL bound tenant verification mismatch.")
                clear_db_rls_context()
        except Exception as exc:
            raise CommandError(
                f"PostgreSQL RLS signing key synchronization verification failed: {exc.__class__.__name__}"
            ) from exc

    def handle(self, *args, **options) -> None:
        if connection.vendor != "postgresql":
            self.stdout.write(
                self.style.WARNING("Skipping sync_rls_signing_key: active backend is not PostgreSQL.")
            )
            return

        candidate_key = self._resolve_key(options)
        key_id = signing_key_fingerprint(candidate_key)
        runtime_role = options["check_runtime_role"]

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SELECT to_regclass('rls_internal.context_keys')")
                if cursor.fetchone()[0] is None:
                    raise CommandError(
                        "rls_internal.context_keys does not exist. Run migrations first."
                    )

                acl_status = self._verify_runtime_isolation(cursor, runtime_role)

                if options["verify_only"]:
                    self._verify_hmac_roundtrip(cursor, candidate_key)
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Verified RLS signing key synchronization (key_id={key_id}; {acl_status})."
                        )
                    )
                    return

                cursor.execute(
                    """
                    INSERT INTO rls_internal.context_keys (id, signing_secret, rotated_at)
                    VALUES (1, %s, now())
                    ON CONFLICT (id) DO UPDATE
                        SET signing_secret = EXCLUDED.signing_secret,
                            rotated_at = now()
                    RETURNING rotated_at;
                    """,
                    [candidate_key],
                )
                rotated_at = cursor.fetchone()[0]
                self._verify_hmac_roundtrip(cursor, candidate_key)

        self.stdout.write(
            self.style.SUCCESS(
                f"Synchronized rls_internal.context_keys (key_id={key_id}, rotated_at={rotated_at.isoformat()}; {acl_status})."
            )
        )
