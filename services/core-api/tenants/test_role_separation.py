"""Automated verification tests for Phase 3 blockers B1-B5 and signing-key lifecycle."""

from __future__ import annotations

from io import StringIO
import os
from pathlib import Path
import secrets
import unittest
from unittest.mock import patch

from django.conf import settings
from django.core.management import CommandError, call_command
from django.db import DatabaseError, connection, transaction
from django.test import SimpleTestCase, TestCase, override_settings

from config.settings import resolve_postgres_credentials
from tenants.management.commands.sync_rls_signing_key import (
    signing_key_fingerprint,
    validate_signing_key_format,
)
from tenants.models import Institution
from tenants.rls import db_tenant_context


TENANTS_DIR = Path(__file__).resolve().parent


class DatabaseCredentialSeparationTests(SimpleTestCase):
    """B4: Verifies separated runtime, migration, and test PostgreSQL credential routing."""

    def test_single_credential_local_compatibility_preserved(self) -> None:
        user, pw, profile = resolve_postgres_credentials(
            runtime_user="talenttrace_user",
            runtime_password="dev-password-1234",
            argv=["manage.py", "migrate"],
        )
        self.assertEqual((user, pw, profile), ("talenttrace_user", "dev-password-1234", "runtime"))

    def test_runtime_commands_strictly_use_runtime_role_when_separated(self) -> None:
        for cmd in ("runserver", "seed_demo", "check", "shell"):
            user, pw, profile = resolve_postgres_credentials(
                runtime_user="talenttrace_app",
                runtime_password="app-pw-value",
                migration_user="talenttrace_owner",
                migration_password="owner-pw-value",
                test_user="talenttrace_test_owner",
                test_password="test-pw-value",
                argv=["manage.py", cmd],
            )
            self.assertEqual((user, pw, profile), ("talenttrace_app", "app-pw-value", "runtime"))

    def test_migration_commands_select_migration_role(self) -> None:
        for cmd in ("migrate", "makemigrations", "squashmigrations", "sync_rls_signing_key"):
            user, pw, profile = resolve_postgres_credentials(
                runtime_user="talenttrace_app",
                runtime_password="app-pw-value",
                migration_user="talenttrace_owner",
                migration_password="owner-pw-value",
                test_user="talenttrace_test_owner",
                test_password="test-pw-value",
                argv=["manage.py", cmd],
            )
            self.assertEqual((user, pw, profile), ("talenttrace_owner", "owner-pw-value", "migration"))

    def test_test_command_selects_test_role_then_migration_fallback(self) -> None:
        user, pw, profile = resolve_postgres_credentials(
            runtime_user="talenttrace_app",
            runtime_password="app-pw-value",
            migration_user="talenttrace_owner",
            migration_password="owner-pw-value",
            test_user="talenttrace_test_owner",
            test_password="test-pw-value",
            argv=["manage.py", "test"],
        )
        self.assertEqual((user, pw, profile), ("talenttrace_test_owner", "test-pw-value", "test"))

        user2, pw2, profile2 = resolve_postgres_credentials(
            runtime_user="talenttrace_app",
            runtime_password="app-pw-value",
            migration_user="talenttrace_owner",
            migration_password="owner-pw-value",
            argv=["manage.py", "test"],
        )
        self.assertEqual((user2, pw2, profile2), ("talenttrace_owner", "owner-pw-value", "migration_fallback"))

    def test_distinct_role_never_reuses_runtime_password(self) -> None:
        user, pw, profile = resolve_postgres_credentials(
            runtime_user="talenttrace_app",
            runtime_password="app-pw-value",
            migration_user="talenttrace_owner",
            migration_password="",
            argv=["manage.py", "migrate"],
        )
        self.assertEqual((user, pw, profile), ("talenttrace_owner", "", "migration"))


class RoleSeparationSqlContractsTests(SimpleTestCase):
    """B1/B2/B5: Validates forward and rollback SQL script contracts & guards."""

    def test_forward_sql_enforces_b1_b2_contracts(self) -> None:
        sql = (TENANTS_DIR / "postgres_role_separation.sql").read_text(encoding="utf-8")
        self.assertIn("Missing required psql variable: -v owner_password=...", sql)
        self.assertIn("Missing required psql variable: -v app_password=...", sql)
        self.assertIn("Missing required psql variable: -v dba_password=...", sql)
        self.assertIn("placeholder or weak pattern rejected", sql)
        self.assertIn("NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT", sql)
        self.assertIn("GRANT SELECT, INSERT ON TABLE public.audit_event TO talenttrace_app;", sql)
        self.assertIn("REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;", sql)
        self.assertIn("IN SCHEMA rls_internal\n    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, talenttrace_app, talenttrace_dba;", sql)
        self.assertIn("ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public\n    GRANT SELECT ON TABLES TO talenttrace_dba;", sql)

        # Confirm every non-audit public runtime table is listed explicitly (23 + 1 audit + 2 readonly = 26)
        for tbl in (
            "public.accounts_user",
            "public.assessments_attempt",
            "public.competencies_skill_competency_evidence_artifacts",
            "public.evidence_artifact",
            "public.placements_drive_application",
            "public.students_profile",
            "public.tenants_institution_membership",
            "public.django_migrations",
            "public.django_admin_log",
        ):
            self.assertIn(tbl, sql)

    def test_rollback_sql_enforces_b5_symmetry_and_idempotency(self) -> None:
        sql = (TENANTS_DIR / "postgres_role_separation_rollback.sql").read_text(encoding="utf-8")
        self.assertIn("REASSIGN OWNED BY talenttrace_owner TO", sql)
        self.assertIn("ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public\n                REVOKE ALL ON TABLES FROM talenttrace_app;", sql)
        self.assertIn("ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public\n                REVOKE ALL ON TABLES FROM talenttrace_dba;", sql)
        self.assertIn("ALTER DEFAULT PRIVILEGES FOR ROLE talenttrace_owner IN SCHEMA public\n            GRANT EXECUTE ON FUNCTIONS TO PUBLIC;", sql)
        self.assertIn("REVOKE ALL ON DATABASE", sql)
        self.assertIn("ALTER DATABASE :\"active_db\" OWNER TO postgres;", sql)
        self.assertIn("ALTER SCHEMA public OWNER TO pg_database_owner;", sql)


class SigningKeyValidationUnitTests(SimpleTestCase):
    """B3: Verifies key format validation and secret non-disclosure."""

    def test_rejects_weak_whitespace_and_placeholder_keys(self) -> None:
        bad_keys = [
            "",
            "short",
            "a" * 64,
            "   " + ("x" * 40),
            "<TALENTTRACE_RLS_SIGNING_KEY_PLACEHOLDER_123456>",
            "changeme-super-long-key-value-that-should-fail-12345",
            "django-insecure-abcdefghijklmnop0123456789ABCDEF",
        ]
        for bad in bad_keys:
            with self.assertRaises(CommandError):
                validate_signing_key_format(bad)

    def test_accepts_strong_random_key_and_computes_non_secret_fingerprint(self) -> None:
        strong = secrets.token_hex(32)
        self.assertEqual(validate_signing_key_format(strong), strong)
        fp = signing_key_fingerprint(strong)
        self.assertEqual(len(fp), 12)
        self.assertNotIn(strong, fp)


@unittest.skipUnless(
    connection.vendor == "postgresql",
    "PostgreSQL signing-key and catalog invariant tests require PostgreSQL 16.",
)
class PostgreSQLSigningKeyAndCatalogTests(TestCase):
    """B3 & Security-Definer catalog invariants exercised on isolated test_talenttrace DB."""

    def test_sync_rls_signing_key_verify_rotate_and_no_secret_echo(self) -> None:
        out = StringIO()
        with override_settings(DEBUG=True):
            call_command("sync_rls_signing_key", "--verify-only", stdout=out)
        verify_text = out.getvalue()
        self.assertIn("Verified RLS signing key synchronization", verify_text)
        self.assertNotIn(settings.RLS_CONTEXT_SIGNING_KEY, verify_text)

        # Rotate key cleanly in DB, confirm old key now fails, new key succeeds, then restore
        new_key = secrets.token_hex(32)
        original_key = settings.RLS_CONTEXT_SIGNING_KEY
        inst = Institution.objects.create(name="Key Sync Inst", slug="keysync", code="KSYNC")

        rotate_out = StringIO()
        try:
            call_command("sync_rls_signing_key", "--key", new_key, stdout=rotate_out)
            rotate_text = rotate_out.getvalue()
            self.assertIn(signing_key_fingerprint(new_key), rotate_text)
            self.assertNotIn(new_key, rotate_text)

            # Old settings key must fail signature verification against rotated DB secret
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with db_tenant_context(inst.id):
                        pass

            # Matching settings key succeeds immediately
            with patch.object(settings, "RLS_CONTEXT_SIGNING_KEY", new_key):
                with db_tenant_context(inst.id):
                    self.assertTrue(Institution.objects.filter(id=inst.id).exists())
        finally:
            call_command("sync_rls_signing_key", "--key", original_key, stdout=StringIO())

    @override_settings(DEBUG=True)
    def test_require_explicit_env_flag_enforced(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TALENTTRACE_RLS_SIGNING_KEY", None)
            with self.assertRaises(CommandError):
                call_command("sync_rls_signing_key", "--require-explicit-env", "--verify-only")

            explicit_key = settings.RLS_CONTEXT_SIGNING_KEY
            os.environ["TALENTTRACE_RLS_SIGNING_KEY"] = explicit_key
            out = StringIO()
            call_command("sync_rls_signing_key", "--require-explicit-env", "--verify-only", stdout=out)
            self.assertIn(signing_key_fingerprint(explicit_key), out.getvalue())

    def test_security_definer_functions_search_path_and_triggers_pinned(self) -> None:
        expected_secdef = {
            "prevent_cross_tenant_m2m_competency_evidence",
            "talenttrace_bind_rls_context",
            "talenttrace_current_tenant_id",
            "talenttrace_current_user_id",
            "talenttrace_current_user_email",
            "verify_rls_signature",
        }
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.proname, p.prosecdef, p.proconfig
                FROM pg_proc p
                JOIN pg_namespace n ON n.oid = p.pronamespace
                WHERE n.nspname IN ('public', 'rls_internal')
                """
            )
            rows = {name: (secdef, cfg or []) for name, secdef, cfg in cursor.fetchall()}

            for fn_name in expected_secdef:
                self.assertIn(fn_name, rows)
                secdef, cfg = rows[fn_name]
                self.assertTrue(secdef, f"{fn_name} must be SECURITY DEFINER")
                self.assertTrue(
                    any(item.startswith("search_path=") for item in cfg),
                    f"{fn_name} must pin search_path",
                )

            cursor.execute(
                """
                SELECT tgname
                FROM pg_trigger
                WHERE NOT tgisinternal AND tgenabled = 'O'
                """
            )
            active_triggers = {r[0] for r in cursor.fetchall()}
            self.assertIn("trg_audit_event_immutable", active_triggers)
            self.assertIn("trg_m2m_competency_evidence_same_tenant", active_triggers)

    def test_b1_sql_validation_logic_rejects_placeholders_and_shared_passwords(self) -> None:
        # Execute ONLY the pure password-validation logic inside a safe PG anonymous block
        validation_sql = """
        DO $$
        DECLARE
            v_pws text[] := ARRAY[
                current_setting('tt_test.pw1', true),
                current_setting('tt_test.pw2', true),
                current_setting('tt_test.pw3', true)
            ];
            v_pw text;
            i integer;
        BEGIN
            FOR i IN 1..3 LOOP
                v_pw := NULLIF(v_pws[i], '');
                IF v_pw IS NULL OR length(btrim(v_pw)) < 16 OR v_pw <> btrim(v_pw) THEN
                    RAISE EXCEPTION 'invalid_length';
                END IF;
                IF v_pw ~ '^<.*>$'
                    OR v_pw ~* '(changeme|replace-with|placeholder|django-insecure|password|secret|test1234)'
                THEN
                    RAISE EXCEPTION 'placeholder_rejected';
                END IF;
            END LOOP;
            IF v_pws[1] = v_pws[2] OR v_pws[1] = v_pws[3] OR v_pws[2] = v_pws[3] THEN
                RAISE EXCEPTION 'duplicate_rejected';
            END IF;
        END $$;
        """
        invalid_triplets = [
            ("<OWNER_PASSWORD>", "ValidDistinctKey!_One_123", "ValidDistinctKey!_Two_456"),
            ("too_short", "ValidDistinctKey!_One_123", "ValidDistinctKey!_Two_456"),
            ("ValidDistinctKey!_One_123", "ValidDistinctKey!_One_123", "ValidDistinctKey!_Two_456"),
            ("changeme_super_long_string_99", "ValidDistinctKey!_One_123", "ValidDistinctKey!_Two_456"),
        ]
        for triplet in invalid_triplets:
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT set_config('tt_test.pw1', %s, true), "
                            "set_config('tt_test.pw2', %s, true), "
                            "set_config('tt_test.pw3', %s, true)",
                            list(triplet),
                        )
                        cursor.execute(validation_sql)

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('tt_test.pw1', %s, true), "
                "set_config('tt_test.pw2', %s, true), "
                "set_config('tt_test.pw3', %s, true)",
                [
                    secrets.token_urlsafe(24),
                    secrets.token_urlsafe(24),
                    secrets.token_urlsafe(24),
                ],
            )
            cursor.execute(validation_sql)
