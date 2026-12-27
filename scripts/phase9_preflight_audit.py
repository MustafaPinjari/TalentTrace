"""Non-destructive Phase 9 PostgreSQL 16 preflight & security audit script."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

CORE_DIR = Path(__file__).resolve().parents[1] / "services" / "core-api"
sys.path.insert(0, str(CORE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402
from django.db.migrations.executor import MigrationExecutor  # noqa: E402


def run_preflight() -> dict:
    db_cfg = settings.DATABASES["default"]
    if str(db_cfg.get("PORT", "")) == "5433":
        raise RuntimeError("Safety block: refusing to audit port 5433 (PG19 untouched).")

    executor = MigrationExecutor(connection)
    unapplied = executor.migration_plan(executor.loader.graph.leaf_nodes())

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT current_database(), current_user, version(),
                   (SELECT rolsuper FROM pg_roles WHERE rolname = current_user),
                   (SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user),
                   (SELECT rolcreatedb FROM pg_roles WHERE rolname = current_user),
                   (SELECT rolcreaterole FROM pg_roles WHERE rolname = current_user);
            """
        )
        db_name, role_name, pg_version, is_super, is_bypass, is_createdb, is_createrole = cursor.fetchone()

        cursor.execute(
            """
            SELECT count(*) FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relforcerowsecurity;
            """
        )
        force_rls_count = int(cursor.fetchone()[0])

        cursor.execute(
            """
            SELECT count(*) FROM pg_trigger
            WHERE tgname IN ('trg_audit_event_immutable', 'trg_m2m_competency_evidence_same_tenant');
            """
        )
        trigger_count = int(cursor.fetchone()[0])

        cursor.execute(
            "SELECT rolname FROM pg_roles WHERE rolname IN ('talenttrace_owner', 'talenttrace_app', 'talenttrace_dba', 'talenttrace_backup') ORDER BY rolname;"
        )
        separated_roles = [r[0] for r in cursor.fetchall()]

    role_sep_sql = CORE_DIR / "tenants" / "postgres_role_separation.sql"
    role_rb_sql = CORE_DIR / "tenants" / "postgres_role_separation_rollback.sql"
    backup_sql = CORE_DIR / "tenants" / "postgres_backup_role.sql"

    return {
        "database_name": db_name,
        "port": str(db_cfg.get("PORT", "5432")),
        "active_role": role_name,
        "postgres_version": pg_version.split(" on ")[0],
        "role_flags": {
            "superuser": bool(is_super),
            "bypassrls": bool(is_bypass),
            "createdb": bool(is_createdb),
            "createrole": bool(is_createrole),
        },
        "force_rls_tables": force_rls_count,
        "security_triggers": trigger_count,
        "unapplied_migrations": len(unapplied),
        "separated_roles_present_on_server": separated_roles,
        "cutover_artifacts_present": {
            "role_separation_sql": role_sep_sql.exists(),
            "role_separation_rollback_sql": role_rb_sql.exists(),
            "backup_role_sql": backup_sql.exists(),
        },
        "cutover_executed_on_live_db": set(["talenttrace_owner", "talenttrace_app", "talenttrace_dba"]).issubset(set(separated_roles)),
    }


if __name__ == "__main__":
    report = run_preflight()
    print(json.dumps(report, indent=2))
