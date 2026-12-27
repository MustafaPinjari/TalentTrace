"""Enable FORCE RLS and composite tenant FKs across all Phase 4 enterprise tenant tables."""

from django.db import migrations


PHASE4_TENANT_TABLES = (
    "integrations_github_oauth_nonce",
    "integrations_sis_connector",
    "integrations_sis_sync_run",
    "tenants_sso_provider",
    "tenants_sso_nonce",
    "notifications_device_token",
    "billing_tenant_subscription",
    "billing_usage_meter",
    "billing_usage_event",
)

PHASE4_COMPOSITE_FKS = (
    (
        "tenants_sso_nonce",
        "fk_sso_nonce_provider_tenant",
        "(institution_id, provider_id) REFERENCES tenants_sso_provider (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "integrations_sis_sync_run",
        "fk_sis_sync_connector_tenant",
        "(institution_id, connector_id) REFERENCES integrations_sis_connector (institution_id, id) ON DELETE SET NULL",
    ),
)


def _apply_phase4_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, constraint_name, definition in PHASE4_COMPOSITE_FKS:
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")
            cursor.execute(
                f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} FOREIGN KEY {definition};"
            )

        for table in PHASE4_TENANT_TABLES:
            cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(
                f"""
                CREATE POLICY tenant_isolation_policy ON {table}
                    USING (institution_id = talenttrace_current_tenant_id())
                    WITH CHECK (institution_id = talenttrace_current_tenant_id());
                """
            )


def _revert_phase4_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table in reversed(PHASE4_TENANT_TABLES):
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        for table, constraint_name, _ in reversed(PHASE4_COMPOSITE_FKS):
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0008_ssoidentityprovider_ssostatenonce_and_more"),
        ("integrations", "0003_sisconnectorconfig_sissyncrun_and_more"),
        ("notifications", "0002_devicepushtoken"),
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(_apply_phase4_rls, _revert_phase4_rls),
    ]
