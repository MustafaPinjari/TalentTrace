"""Ensure PostgreSQL append-only BEFORE UPDATE/DELETE trigger exists on audit_event."""

from django.db import migrations


TRIGGER_FORWARD_SQL = """
CREATE OR REPLACE FUNCTION prevent_audit_event_mutation()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_event ledger is strictly append-only (%% is prohibited)', TG_OP;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_event_immutable ON audit_event;
CREATE TRIGGER trg_audit_event_immutable
    BEFORE UPDATE OR DELETE ON audit_event
    FOR EACH ROW
    EXECUTE FUNCTION prevent_audit_event_mutation();
"""

TRIGGER_REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_audit_event_immutable ON audit_event;
DROP FUNCTION IF EXISTS prevent_audit_event_mutation();
"""


def _install_trigger(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE OR REPLACE FUNCTION prevent_audit_event_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'audit_event ledger is strictly append-only (% is prohibited)', TG_OP;
            END;
            $$ LANGUAGE plpgsql;

            DROP TRIGGER IF EXISTS trg_audit_event_immutable ON audit_event;
            CREATE TRIGGER trg_audit_event_immutable
                BEFORE UPDATE OR DELETE ON audit_event
                FOR EACH ROW
                EXECUTE FUNCTION prevent_audit_event_mutation();
            """
        )


def _remove_trigger(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(TRIGGER_REVERSE_SQL)


class Migration(migrations.Migration):
    dependencies = [
        ("audit", "0002_alter_auditevent_options_auditevent_sequence_number_and_more"),
    ]

    operations = [
        migrations.RunPython(_install_trigger, _remove_trigger),
    ]
