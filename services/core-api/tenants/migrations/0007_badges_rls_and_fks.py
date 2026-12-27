"""Enable FORCE RLS and composite tenant FKs for Achievement Badges tables."""

from django.db import migrations


BADGE_TENANT_TABLES = (
    "badges_definition",
    "badges_award",
)

BADGE_COMPOSITE_FKS = (
    (
        "badges_award",
        "fk_badge_award_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "badges_award",
        "fk_badge_award_def_tenant",
        "(institution_id, badge_id) REFERENCES badges_definition (institution_id, id) ON DELETE CASCADE",
    ),
)


def _apply_badge_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, constraint_name, definition in BADGE_COMPOSITE_FKS:
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")
            cursor.execute(
                f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} FOREIGN KEY {definition};"
            )

        for table in BADGE_TENANT_TABLES:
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


def _revert_badge_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table in reversed(BADGE_TENANT_TABLES):
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        for table, constraint_name, _ in reversed(BADGE_COMPOSITE_FKS):
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0006_phase3_rls_and_fks"),
        ("badges", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(_apply_badge_rls, _revert_badge_rls),
    ]
