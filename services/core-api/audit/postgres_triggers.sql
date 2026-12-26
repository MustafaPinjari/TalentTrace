-- PostgreSQL 16/19 append-only enforcement triggers for audit_event.
-- Apply once to PostgreSQL after running Django migrations:
--   psql -U talenttrace -d talenttrace_dev -p 5433 -f services/core-api/audit/postgres_triggers.sql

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
