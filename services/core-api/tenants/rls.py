"""Transaction-local PostgreSQL Row-Level Security (RLS) context helpers.

All tenant and user identity context variables are applied strictly inside an
active PostgreSQL transaction via SECURITY DEFINER cryptographic HMAC binding
(`talenttrace_bind_rls_context`), preventing:
- cross-request / pooled connection leakage (CONN_MAX_AGE),
- silent SET LOCAL no-ops outside atomic transactions, and
- unsigned SQL-level `set_config('app.current_tenant_id', ...)` forgery.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import hmac
import uuid
from typing import Callable, TypeVar

from django.conf import settings
from django.db import connection, transaction

T = TypeVar("T")


def is_postgresql() -> bool:
    return connection.vendor == "postgresql"


def _require_atomic_postgres(operation: str) -> None:
    if is_postgresql() and not connection.in_atomic_block:
        raise transaction.TransactionManagementError(
            f"PostgreSQL RLS context operation '{operation}' requires an active atomic transaction."
        )


def _get_setting(name: str) -> str:
    if not is_postgresql():
        return ""
    with connection.cursor() as cursor:
        cursor.execute("SELECT COALESCE(current_setting(%s, true), '')", [name])
        row = cursor.fetchone()
        return row[0] if row else ""


def _validate_uuid_str(raw_value: uuid.UUID | str, label: str) -> str:
    if isinstance(raw_value, uuid.UUID):
        return str(raw_value)
    return str(uuid.UUID(str(raw_value)))


def _sign_context_payload(
    *,
    tenant_id: str,
    user_id: str,
    user_email: str,
    backend_pid: int,
    tx_timestamp: str,
) -> str:
    signing_key = getattr(settings, "RLS_CONTEXT_SIGNING_KEY", "")
    canonical = f"{tenant_id}|{user_id}|{user_email}|{backend_pid}|{tx_timestamp}"
    return hmac.new(
        signing_key.encode("utf-8"),
        canonical.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _bind_signed_postgres_context(
    *,
    tenant_id: str,
    user_id: str,
    user_email: str,
) -> None:
    if not is_postgresql():
        return
    _require_atomic_postgres("bind_rls_context")
    normalized_email = (user_email or "").strip().lower()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_backend_pid(), "
            "to_char(transaction_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"')"
        )
        backend_pid, tx_timestamp = cursor.fetchone()
        signature = _sign_context_payload(
            tenant_id=tenant_id,
            user_id=user_id,
            user_email=normalized_email,
            backend_pid=backend_pid,
            tx_timestamp=tx_timestamp,
        )
        cursor.execute(
            "SELECT talenttrace_bind_rls_context(%s::uuid, %s::uuid, %s, %s)",
            [
                tenant_id or None,
                user_id or None,
                normalized_email,
                signature,
            ],
        )


def _clear_setting(name: str) -> None:
    if not is_postgresql():
        return
    # Clear inside transaction cleanly or reset session GUC if called after transaction exit.
    is_local = bool(connection.in_atomic_block)
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config(%s, '', %s)", [name, is_local])


def set_db_user_context(
    user_id: uuid.UUID | str | None = None,
    *,
    user_email: str = "",
) -> None:
    """Bind signed user identity within the active PostgreSQL transaction."""
    if not is_postgresql():
        return
    _require_atomic_postgres("set_db_user_context")
    uid = _validate_uuid_str(user_id, "user_id") if user_id else ""
    current_tenant = get_db_tenant_context()
    _bind_signed_postgres_context(
        tenant_id=current_tenant,
        user_id=uid,
        user_email=user_email,
    )


def set_db_tenant_context(
    institution_id: uuid.UUID | str,
    *,
    user_id: uuid.UUID | str | None = None,
    user_email: str = "",
) -> str:
    """Bind signed tenant UUID strictly within an active PostgreSQL transaction."""
    tenant_str = _validate_uuid_str(institution_id, "institution_id")
    if not is_postgresql():
        return tenant_str
    _require_atomic_postgres("set_db_tenant_context")
    if user_id is not None:
        uid = _validate_uuid_str(user_id, "user_id")
        email = user_email
    else:
        uid = _get_setting("app.current_user_id")
        email = _get_setting("app.current_user_email")
    _bind_signed_postgres_context(
        tenant_id=tenant_str,
        user_id=uid,
        user_email=email,
    )
    return tenant_str


def clear_db_rls_context() -> None:
    """Clear all RLS context GUCs and cryptographic signature."""
    if not is_postgresql():
        return
    for name in (
        "app.current_context_sig",
        "app.current_tenant_id",
        "app.current_user_id",
        "app.current_user_email",
    ):
        _clear_setting(name)


def get_db_tenant_context() -> str:
    """Return the verified PostgreSQL transaction tenant UUID string or empty string."""
    if not is_postgresql():
        return ""
    with connection.cursor() as cursor:
        cursor.execute("SELECT COALESCE(talenttrace_current_tenant_id()::text, '')")
        row = cursor.fetchone()
        return row[0] if row else ""


@contextmanager
def db_user_context(
    user_id: uuid.UUID | str | None = None,
    *,
    user_email: str = "",
):
    """Execute queries under a transaction-local signed user RLS context and restore prior state."""
    if not is_postgresql():
        yield
        return

    prev_tenant = get_db_tenant_context()
    prev_uid = _get_setting("app.current_user_id")
    prev_email = _get_setting("app.current_user_email")
    with transaction.atomic():
        uid = _validate_uuid_str(user_id, "user_id") if user_id else ""
        _bind_signed_postgres_context(
            tenant_id=prev_tenant,
            user_id=uid,
            user_email=user_email,
        )
        try:
            yield
        finally:
            if connection.in_atomic_block and not connection.needs_rollback:
                if prev_tenant or prev_uid or prev_email:
                    _bind_signed_postgres_context(
                        tenant_id=prev_tenant,
                        user_id=prev_uid,
                        user_email=prev_email,
                    )
                else:
                    clear_db_rls_context()


@contextmanager
def db_tenant_context(
    institution_id: uuid.UUID | str,
    *,
    user_id: uuid.UUID | str | None = None,
    user_email: str = "",
):
    """Execute queries inside an atomic PostgreSQL transaction bound to one institution.

    Restores any outer transaction's tenant context on exit so nested savepoints or
    consecutive transactions never leak tenant identity.
    """
    tenant_str = _validate_uuid_str(institution_id, "institution_id")
    if not is_postgresql():
        yield tenant_str
        return

    prev_tenant = get_db_tenant_context()
    prev_uid = _get_setting("app.current_user_id")
    prev_email = _get_setting("app.current_user_email")
    with transaction.atomic():
        set_db_tenant_context(tenant_str, user_id=user_id, user_email=user_email)
        try:
            yield tenant_str
        finally:
            if connection.in_atomic_block and not connection.needs_rollback:
                if prev_tenant or prev_uid or prev_email:
                    _bind_signed_postgres_context(
                        tenant_id=prev_tenant,
                        user_id=prev_uid,
                        user_email=prev_email,
                    )
                else:
                    clear_db_rls_context()


def execute_for_tenant(
    institution_id: uuid.UUID | str,
    fn: Callable[..., T],
    *args,
    **kwargs,
) -> T:
    """Standard wrapper for background tasks / Celery jobs requiring verified tenant RLS."""
    with db_tenant_context(institution_id):
        return fn(*args, **kwargs)
