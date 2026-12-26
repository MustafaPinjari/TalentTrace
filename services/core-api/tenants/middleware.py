"""Middleware ensuring HTTP requests execute with transaction-scoped PostgreSQL RLS state."""

from __future__ import annotations

from django.db import connection, transaction

from .rls import clear_db_rls_context, is_postgresql, set_db_user_context


class TenantRlsContextMiddleware:
    """Wraps PostgreSQL requests in an atomic block so transaction-local RLS GUCs persist and auto-clear."""

    def __init__(self, get_response):
        self.get_response = get_response

    def _run_with_rls_context(self, request):
        clear_db_rls_context()
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and user.is_active:
            set_db_user_context(user_id=user.id, user_email=getattr(user, "email", ""))
        return self.get_response(request)

    def __call__(self, request):
        if not is_postgresql():
            return self._run_with_rls_context(request)

        try:
            with transaction.atomic():
                response = self._run_with_rls_context(request)
                return response
        finally:
            if not connection.in_atomic_block or not connection.needs_rollback:
                clear_db_rls_context()
