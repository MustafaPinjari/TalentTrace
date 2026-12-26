"""Enable and FORCE PostgreSQL Row-Level Security across all tenant-scoped tables."""

from django.db import migrations


STRICT_TENANT_TABLES = (
    "students_profile",
    "students_education_record",
    "evidence_artifact",
    "competencies_taxonomy",
    "competencies_skill_competency",
    "competencies_history",
    "assessments_practical_assessment",
    "assessments_question",
    "assessments_attempt",
    "placements_drive",
    "placements_drive_application",
    "audit_event",
)

M2M_COMPETENCY_EVIDENCE_TABLE = "competencies_skill_competency_evidence_artifacts"


FUNCTIONS_FORWARD_SQL = """
CREATE OR REPLACE FUNCTION talenttrace_current_tenant_id()
RETURNS uuid AS $$
DECLARE
    raw_val text;
BEGIN
    raw_val := NULLIF(current_setting('app.current_tenant_id', true), '');
    IF raw_val IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN raw_val::uuid;
EXCEPTION WHEN invalid_text_representation THEN
    RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION talenttrace_current_user_id()
RETURNS uuid AS $$
DECLARE
    raw_val text;
BEGIN
    raw_val := NULLIF(current_setting('app.current_user_id', true), '');
    IF raw_val IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN raw_val::uuid;
EXCEPTION WHEN invalid_text_representation THEN
    RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION talenttrace_current_user_email()
RETURNS text AS $$
BEGIN
    RETURN NULLIF(lower(COALESCE(current_setting('app.current_user_email', true), '')), '');
END;
$$ LANGUAGE plpgsql STABLE;
"""


def _apply_postgresql_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        cursor.execute(FUNCTIONS_FORWARD_SQL)

        for table in STRICT_TENANT_TABLES:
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

        # M2M join table scoped via parent SkillCompetency row tenant
        cursor.execute(
            f"ALTER TABLE {M2M_COMPETENCY_EVIDENCE_TABLE} ENABLE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            f"ALTER TABLE {M2M_COMPETENCY_EVIDENCE_TABLE} FORCE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            f"DROP POLICY IF EXISTS tenant_isolation_policy ON {M2M_COMPETENCY_EVIDENCE_TABLE};"
        )
        cursor.execute(
            f"""
            CREATE POLICY tenant_isolation_policy ON {M2M_COMPETENCY_EVIDENCE_TABLE}
                USING (
                    EXISTS (
                        SELECT 1 FROM competencies_skill_competency c
                        WHERE c.id = skillcompetency_id
                          AND c.institution_id = talenttrace_current_tenant_id()
                    )
                )
                WITH CHECK (
                    EXISTS (
                        SELECT 1 FROM competencies_skill_competency c
                        WHERE c.id = skillcompetency_id
                          AND c.institution_id = talenttrace_current_tenant_id()
                    )
                );
            """
        )

        # Membership table: tenant isolation + authenticated self-membership read lookup
        cursor.execute(
            "ALTER TABLE tenants_institution_membership ENABLE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "ALTER TABLE tenants_institution_membership FORCE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS membership_select_policy ON tenants_institution_membership;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS membership_write_policy ON tenants_institution_membership;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS membership_update_policy ON tenants_institution_membership;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS membership_delete_policy ON tenants_institution_membership;"
        )
        cursor.execute(
            """
            CREATE POLICY membership_select_policy ON tenants_institution_membership
                FOR SELECT
                USING (
                    institution_id = talenttrace_current_tenant_id()
                    OR user_id = talenttrace_current_user_id()
                );
            """
        )
        cursor.execute(
            """
            CREATE POLICY membership_write_policy ON tenants_institution_membership
                FOR INSERT
                WITH CHECK (institution_id = talenttrace_current_tenant_id());
            """
        )
        cursor.execute(
            """
            CREATE POLICY membership_update_policy ON tenants_institution_membership
                FOR UPDATE
                USING (institution_id = talenttrace_current_tenant_id())
                WITH CHECK (institution_id = talenttrace_current_tenant_id());
            """
        )
        cursor.execute(
            """
            CREATE POLICY membership_delete_policy ON tenants_institution_membership
                FOR DELETE
                USING (institution_id = talenttrace_current_tenant_id());
            """
        )

        # Invitation table: tenant isolation + recipient email read lookup
        cursor.execute(
            "ALTER TABLE tenants_institution_invitation ENABLE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "ALTER TABLE tenants_institution_invitation FORCE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS invitation_select_policy ON tenants_institution_invitation;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS invitation_write_policy ON tenants_institution_invitation;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS invitation_update_policy ON tenants_institution_invitation;"
        )
        cursor.execute(
            "DROP POLICY IF EXISTS invitation_delete_policy ON tenants_institution_invitation;"
        )
        cursor.execute(
            """
            CREATE POLICY invitation_select_policy ON tenants_institution_invitation
                FOR SELECT
                USING (
                    institution_id = talenttrace_current_tenant_id()
                    OR lower(email) = talenttrace_current_user_email()
                );
            """
        )
        cursor.execute(
            """
            CREATE POLICY invitation_write_policy ON tenants_institution_invitation
                FOR INSERT
                WITH CHECK (institution_id = talenttrace_current_tenant_id());
            """
        )
        cursor.execute(
            """
            CREATE POLICY invitation_update_policy ON tenants_institution_invitation
                FOR UPDATE
                USING (institution_id = talenttrace_current_tenant_id())
                WITH CHECK (institution_id = talenttrace_current_tenant_id());
            """
        )
        cursor.execute(
            """
            CREATE POLICY invitation_delete_policy ON tenants_institution_invitation
                FOR DELETE
                USING (institution_id = talenttrace_current_tenant_id());
            """
        )


def _revert_postgresql_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table in STRICT_TENANT_TABLES + (M2M_COMPETENCY_EVIDENCE_TABLE,):
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        for policy in (
            "membership_select_policy",
            "membership_write_policy",
            "membership_update_policy",
            "membership_delete_policy",
        ):
            cursor.execute(
                f"DROP POLICY IF EXISTS {policy} ON tenants_institution_membership;"
            )
        cursor.execute(
            "ALTER TABLE tenants_institution_membership NO FORCE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "ALTER TABLE tenants_institution_membership DISABLE ROW LEVEL SECURITY;"
        )

        for policy in (
            "invitation_select_policy",
            "invitation_write_policy",
            "invitation_update_policy",
            "invitation_delete_policy",
        ):
            cursor.execute(
                f"DROP POLICY IF EXISTS {policy} ON tenants_institution_invitation;"
            )
        cursor.execute(
            "ALTER TABLE tenants_institution_invitation NO FORCE ROW LEVEL SECURITY;"
        )
        cursor.execute(
            "ALTER TABLE tenants_institution_invitation DISABLE ROW LEVEL SECURITY;"
        )

        cursor.execute("DROP FUNCTION IF EXISTS talenttrace_current_user_email();")
        cursor.execute("DROP FUNCTION IF EXISTS talenttrace_current_user_id();")
        cursor.execute("DROP FUNCTION IF EXISTS talenttrace_current_tenant_id();")


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0001_initial"),
        ("students", "0002_studentprofile_career_interests_and_more"),
        ("evidence", "0003_evidenceartifact_ai_confidence_score_and_more"),
        ("competencies", "0004_skillcompetency_ai_confidence_score_and_more"),
        ("assessments", "0003_assessmentattempt_execution_mode_and_more"),
        ("placements", "0002_initial"),
        ("audit", "0002_alter_auditevent_options_auditevent_sequence_number_and_more"),
    ]

    operations = [
        migrations.RunPython(_apply_postgresql_rls, _revert_postgresql_rls),
    ]
