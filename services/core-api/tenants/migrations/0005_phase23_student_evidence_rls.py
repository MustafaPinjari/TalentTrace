"""Milestone M1: Enable FORCE RLS, composite FKs, and append-only trigger for Phase 2.3 models."""

from django.db import migrations


STRICT_M1_TABLES = (
    "students_department",
    "students_import_batch",
)

REVISION_TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION public.prevent_evidence_revision_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $$
BEGIN
    RAISE EXCEPTION 'evidence_revision is append-only; UPDATE and DELETE are forbidden.'
        USING ERRCODE = '42501';
END;
$$;

DROP TRIGGER IF EXISTS trg_evidence_revision_immutable ON evidence_revision;
CREATE TRIGGER trg_evidence_revision_immutable
    BEFORE UPDATE OR DELETE ON evidence_revision
    FOR EACH ROW
    EXECUTE FUNCTION public.prevent_evidence_revision_mutation();
"""


def _apply_phase23_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        # 1. Composite Foreign Keys (NOT DEFERRABLE)
        cursor.execute(
            "ALTER TABLE students_profile DROP CONSTRAINT IF EXISTS fk_student_department_tenant;"
        )
        cursor.execute(
            """
            ALTER TABLE students_profile
                ADD CONSTRAINT fk_student_department_tenant
                FOREIGN KEY (institution_id, department_ref_id)
                REFERENCES students_department (institution_id, id)
                ON DELETE SET NULL (department_ref_id);
            """
        )

        cursor.execute(
            "ALTER TABLE evidence_revision DROP CONSTRAINT IF EXISTS fk_evidence_revision_parent_tenant;"
        )
        cursor.execute(
            """
            ALTER TABLE evidence_revision
                ADD CONSTRAINT fk_evidence_revision_parent_tenant
                FOREIGN KEY (institution_id, evidence_id)
                REFERENCES evidence_artifact (institution_id, id)
                ON DELETE CASCADE;
            """
        )

        # 2. ENABLE + FORCE RLS on students_department and students_import_batch
        for table in STRICT_M1_TABLES:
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

        # 3. Harden students_profile WITH CHECK for optional department_ref_id
        cursor.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON students_profile;")
        cursor.execute(
            """
            CREATE POLICY tenant_isolation_policy ON students_profile
                USING (institution_id = talenttrace_current_tenant_id())
                WITH CHECK (
                    institution_id = talenttrace_current_tenant_id()
                    AND (
                        department_ref_id IS NULL
                        OR EXISTS (
                            SELECT 1 FROM students_department d
                            WHERE d.id = department_ref_id
                              AND d.institution_id = talenttrace_current_tenant_id()
                        )
                    )
                );
            """
        )

        # 4. ENABLE + FORCE RLS + parent check + append-only trigger on evidence_revision
        cursor.execute("ALTER TABLE evidence_revision ENABLE ROW LEVEL SECURITY;")
        cursor.execute("ALTER TABLE evidence_revision FORCE ROW LEVEL SECURITY;")
        cursor.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON evidence_revision;")
        cursor.execute(
            """
            CREATE POLICY tenant_isolation_policy ON evidence_revision
                USING (institution_id = talenttrace_current_tenant_id())
                WITH CHECK (
                    institution_id = talenttrace_current_tenant_id()
                    AND EXISTS (
                        SELECT 1 FROM evidence_artifact e
                        WHERE e.id = evidence_id
                          AND e.institution_id = talenttrace_current_tenant_id()
                    )
                );
            """
        )
        cursor.execute(REVISION_TRIGGER_SQL)


def _revert_phase23_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        cursor.execute("DROP TRIGGER IF EXISTS trg_evidence_revision_immutable ON evidence_revision;")
        cursor.execute("DROP FUNCTION IF EXISTS public.prevent_evidence_revision_mutation();")

        cursor.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON evidence_revision;")
        cursor.execute("ALTER TABLE evidence_revision NO FORCE ROW LEVEL SECURITY;")
        cursor.execute("ALTER TABLE evidence_revision DISABLE ROW LEVEL SECURITY;")

        for table in STRICT_M1_TABLES:
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        cursor.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON students_profile;")
        cursor.execute(
            """
            CREATE POLICY tenant_isolation_policy ON students_profile
                USING (institution_id = talenttrace_current_tenant_id())
                WITH CHECK (institution_id = talenttrace_current_tenant_id());
            """
        )

        cursor.execute(
            "ALTER TABLE evidence_revision DROP CONSTRAINT IF EXISTS fk_evidence_revision_parent_tenant;"
        )
        cursor.execute(
            "ALTER TABLE students_profile DROP CONSTRAINT IF EXISTS fk_student_department_tenant;"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0004_signed_rls_context_trust"),
        ("students", "0004_studentprofile_created_by_and_more"),
        ("evidence", "0004_evidencerevision_evidenceartifact_academic_term_and_more"),
    ]

    operations = [
        migrations.RunPython(_apply_phase23_rls, _revert_phase23_rls),
    ]
