"""Phase 3A-3D: Enable FORCE RLS and composite tenant FKs for all new tenant tables."""

from django.db import migrations


PHASE3_TENANT_TABLES = (
    "assessments_question_bank",
    "assessments_assignment",
    "placements_interview_round",
    "placements_offer",
    "ops_background_job",
    "integrations_github_connection",
    "integrations_github_repo_evidence",
    "notifications_preference",
    "notifications_notification",
)

PHASE3_COMPOSITE_FKS = (
    (
        "assessments_assignment",
        "fk_assignment_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "assessments_attempt",
        "fk_attempt_assignment_tenant",
        "(institution_id, assignment_id) REFERENCES assessments_assignment (institution_id, id) ON DELETE SET NULL (assignment_id)",
    ),
    (
        "competencies_skill_competency",
        "fk_competency_last_attempt_tenant",
        "(institution_id, last_assessment_attempt_id) REFERENCES assessments_attempt (institution_id, id) ON DELETE SET NULL (last_assessment_attempt_id)",
    ),
    (
        "placements_interview_round",
        "fk_interview_application_tenant",
        "(institution_id, application_id) REFERENCES placements_drive_application (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_interview_round",
        "fk_interview_drive_tenant",
        "(institution_id, drive_id) REFERENCES placements_drive (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_interview_round",
        "fk_interview_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_offer",
        "fk_offer_application_tenant",
        "(institution_id, application_id) REFERENCES placements_drive_application (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_offer",
        "fk_offer_drive_tenant",
        "(institution_id, drive_id) REFERENCES placements_drive (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_offer",
        "fk_offer_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "integrations_github_connection",
        "fk_github_conn_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "integrations_github_repo_evidence",
        "fk_github_repo_conn_tenant",
        "(institution_id, connection_id) REFERENCES integrations_github_connection (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "integrations_github_repo_evidence",
        "fk_github_repo_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
)


def _apply_phase3_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, constraint_name, definition in PHASE3_COMPOSITE_FKS:
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")
            cursor.execute(
                f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} FOREIGN KEY {definition};"
            )

        for table in PHASE3_TENANT_TABLES:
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


def _revert_phase3_rls(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table in reversed(PHASE3_TENANT_TABLES):
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

        for table, constraint_name, _ in reversed(PHASE3_COMPOSITE_FKS):
            cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};")


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0005_phase23_student_evidence_rls"),
        ("competencies", "0006_skillcompetency_appeal_notes_and_more"),
        ("assessments", "0005_questionbankitem_assessmentattempt_attempt_number_and_more"),
        ("placements", "0004_interviewround_placementoffer_and_more"),
        ("ops", "0001_initial"),
        ("integrations", "0001_initial"),
        ("notifications", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(_apply_phase3_rls, _revert_phase3_rls),
    ]
