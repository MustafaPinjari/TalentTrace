"""Enable FORCE RLS and composite tenant FK on students_digital_credential."""

from django.db import migrations


DIGITAL_ID_TABLES = ("students_digital_credential",)

DIGITAL_ID_COMPOSITE_FKS = (
    (
        "students_digital_credential",
        "fk_digital_cred_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
)


def _apply_digital_id_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, constraint_name, definition in DIGITAL_ID_COMPOSITE_FKS:
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")
            cursor.execute(
                f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} FOREIGN KEY {definition};"
            )

        for table in DIGITAL_ID_TABLES:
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


def _revert_digital_id_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table in reversed(DIGITAL_ID_TABLES):
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        for table, constraint_name, _ in reversed(DIGITAL_ID_COMPOSITE_FKS):
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0009_phase4_rls_and_fks"),
        ("students", "0005_studentprofile_identity_verified_and_more"),
        ("competencies", "0007_alter_skillcompetency_ai_inferred_level_and_more"),
    ]

    operations = [
        migrations.RunPython(_apply_digital_id_rls, _revert_digital_id_rls),
    ]
