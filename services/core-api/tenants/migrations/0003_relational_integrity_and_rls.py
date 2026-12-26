"""Phase 1 Remediation: Enforce database-level cross-tenant FK and M2M isolation."""

from django.db import migrations


COMPOSITE_FOREIGN_KEYS = (
    (
        "students_education_record",
        "fk_edu_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "evidence_artifact",
        "fk_evidence_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "competencies_skill_competency",
        "fk_competency_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "competencies_skill_competency",
        "fk_competency_taxonomy_tenant",
        "(institution_id, taxonomy_item_id) REFERENCES competencies_taxonomy (institution_id, id) ON DELETE SET NULL (taxonomy_item_id)",
    ),
    (
        "competencies_history",
        "fk_competency_history_tenant",
        "(institution_id, competency_id) REFERENCES competencies_skill_competency (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "assessments_question",
        "fk_assessment_q_tenant",
        "(institution_id, assessment_id) REFERENCES assessments_practical_assessment (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "assessments_attempt",
        "fk_attempt_assessment_tenant",
        "(institution_id, assessment_id) REFERENCES assessments_practical_assessment (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "assessments_attempt",
        "fk_attempt_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_drive_application",
        "fk_application_drive_tenant",
        "(institution_id, drive_id) REFERENCES placements_drive (institution_id, id) ON DELETE CASCADE",
    ),
    (
        "placements_drive_application",
        "fk_application_student_tenant",
        "(institution_id, student_id) REFERENCES students_profile (institution_id, id) ON DELETE CASCADE",
    ),
)

M2M_TABLE = "competencies_skill_competency_evidence_artifacts"

M2M_TRIGGER_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION prevent_cross_tenant_m2m_competency_evidence()
RETURNS trigger
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
DECLARE
    comp_inst uuid;
    ev_inst uuid;
BEGIN
    SELECT institution_id INTO comp_inst
    FROM public.competencies_skill_competency
    WHERE id = NEW.skillcompetency_id;

    SELECT institution_id INTO ev_inst
    FROM public.evidence_artifact
    WHERE id = NEW.evidenceartifact_id;

    IF comp_inst IS NULL OR ev_inst IS NULL OR comp_inst <> ev_inst THEN
        RAISE EXCEPTION 'Cross-tenant M2M link between competency (%) and evidence (%) is forbidden.',
            NEW.skillcompetency_id, NEW.evidenceartifact_id
            USING ERRCODE = '42501';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_m2m_competency_evidence_same_tenant
    ON competencies_skill_competency_evidence_artifacts;

CREATE TRIGGER trg_m2m_competency_evidence_same_tenant
    BEFORE INSERT OR UPDATE ON competencies_skill_competency_evidence_artifacts
    FOR EACH ROW
    EXECUTE FUNCTION prevent_cross_tenant_m2m_competency_evidence();
"""


CHILD_RLS_POLICIES = (
    (
        "students_education_record",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM students_profile s
            WHERE s.id = student_id
              AND s.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
    (
        "evidence_artifact",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM students_profile s
            WHERE s.id = student_id
              AND s.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
    (
        "competencies_skill_competency",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM students_profile s
            WHERE s.id = student_id
              AND s.institution_id = talenttrace_current_tenant_id()
        )
        AND (
            taxonomy_item_id IS NULL
            OR EXISTS (
                SELECT 1 FROM competencies_taxonomy t
                WHERE t.id = taxonomy_item_id
                  AND t.institution_id = talenttrace_current_tenant_id()
            )
        )
        """,
    ),
    (
        "competencies_history",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM competencies_skill_competency c
            WHERE c.id = competency_id
              AND c.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
    (
        "assessments_question",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM assessments_practical_assessment a
            WHERE a.id = assessment_id
              AND a.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
    (
        "assessments_attempt",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM assessments_practical_assessment a
            WHERE a.id = assessment_id
              AND a.institution_id = talenttrace_current_tenant_id()
        )
        AND EXISTS (
            SELECT 1 FROM students_profile s
            WHERE s.id = student_id
              AND s.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
    (
        "placements_drive_application",
        """
        institution_id = talenttrace_current_tenant_id()
        AND EXISTS (
            SELECT 1 FROM placements_drive d
            WHERE d.id = drive_id
              AND d.institution_id = talenttrace_current_tenant_id()
        )
        AND EXISTS (
            SELECT 1 FROM students_profile s
            WHERE s.id = student_id
              AND s.institution_id = talenttrace_current_tenant_id()
        )
        """,
    ),
)


def _apply_relational_integrity(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, constraint_name, fk_clause in COMPOSITE_FOREIGN_KEYS:
            cursor.execute(
                f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};"
            )
            cursor.execute(
                f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} FOREIGN KEY {fk_clause};"
            )

        cursor.execute(M2M_TRIGGER_FUNCTION_SQL)

        # Dual-side M2M RLS checking BOTH SkillCompetency and EvidenceArtifact institution
        cursor.execute(
            f"DROP POLICY IF EXISTS tenant_isolation_policy ON {M2M_TABLE};"
        )
        cursor.execute(
            f"""
            CREATE POLICY tenant_isolation_policy ON {M2M_TABLE}
                USING (
                    EXISTS (
                        SELECT 1 FROM competencies_skill_competency c
                        WHERE c.id = skillcompetency_id
                          AND c.institution_id = talenttrace_current_tenant_id()
                    )
                    AND EXISTS (
                        SELECT 1 FROM evidence_artifact e
                        WHERE e.id = evidenceartifact_id
                          AND e.institution_id = talenttrace_current_tenant_id()
                    )
                )
                WITH CHECK (
                    EXISTS (
                        SELECT 1 FROM competencies_skill_competency c
                        WHERE c.id = skillcompetency_id
                          AND c.institution_id = talenttrace_current_tenant_id()
                    )
                    AND EXISTS (
                        SELECT 1 FROM evidence_artifact e
                        WHERE e.id = evidenceartifact_id
                          AND e.institution_id = talenttrace_current_tenant_id()
                    )
                );
            """
        )

        # Tighten child-table WITH CHECK expressions
        for table, with_check_sql in CHILD_RLS_POLICIES:
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(
                f"""
                CREATE POLICY tenant_isolation_policy ON {table}
                    USING (institution_id = talenttrace_current_tenant_id())
                    WITH CHECK ({with_check_sql});
                """
            )


def _revert_relational_integrity(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        for table, _ in CHILD_RLS_POLICIES:
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            cursor.execute(
                f"""
                CREATE POLICY tenant_isolation_policy ON {table}
                    USING (institution_id = talenttrace_current_tenant_id())
                    WITH CHECK (institution_id = talenttrace_current_tenant_id());
                """
            )

        cursor.execute(
            f"DROP POLICY IF EXISTS tenant_isolation_policy ON {M2M_TABLE};"
        )
        cursor.execute(
            f"""
            CREATE POLICY tenant_isolation_policy ON {M2M_TABLE}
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

        cursor.execute(
            f"DROP TRIGGER IF EXISTS trg_m2m_competency_evidence_same_tenant ON {M2M_TABLE};"
        )
        cursor.execute(
            "DROP FUNCTION IF EXISTS prevent_cross_tenant_m2m_competency_evidence();"
        )

        for table, constraint_name, _ in reversed(COMPOSITE_FOREIGN_KEYS):
            cursor.execute(
                f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {constraint_name};"
            )


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0002_postgresql_rls_policies"),
        ("students", "0003_studentprofile_uniq_student_profile_inst_id"),
        ("competencies", "0005_competencytaxonomy_uniq_taxonomy_inst_id_and_more"),
        ("assessments", "0004_practicalassessment_uniq_assessment_inst_id"),
        ("placements", "0003_placementdrive_uniq_drive_inst_id"),
    ]

    operations = [
        migrations.RunPython(
            _apply_relational_integrity,
            _revert_relational_integrity,
        ),
    ]
