"""Phase 4 Remediation: Cryptographic HMAC-SHA256 SECURITY DEFINER RLS context binding."""

from django.conf import settings
from django.db import migrations


SIGNED_CONTEXT_FUNCTIONS_SQL = """
CREATE SCHEMA IF NOT EXISTS rls_internal;
REVOKE ALL ON SCHEMA rls_internal FROM PUBLIC;

CREATE TABLE IF NOT EXISTS rls_internal.context_keys (
    id smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    signing_secret text NOT NULL,
    rotated_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON TABLE rls_internal.context_keys FROM PUBLIC;

CREATE OR REPLACE FUNCTION rls_internal.hmac_sha256_hex(key_text text, message_text text)
RETURNS text
LANGUAGE plpgsql
IMMUTABLE
SET search_path = pg_catalog
AS $$
DECLARE
    raw_key bytea;
    ipad bytea := decode(repeat('36', 64), 'hex');
    opad bytea := decode(repeat('5c', 64), 'hex');
    i integer;
    kb integer;
BEGIN
    raw_key := convert_to(COALESCE(key_text, ''), 'UTF8');
    IF octet_length(raw_key) > 64 THEN
        raw_key := sha256(raw_key);
    END IF;
    FOR i IN 0..(octet_length(raw_key) - 1) LOOP
        kb := get_byte(raw_key, i);
        ipad := set_byte(ipad, i, kb # 54);
        opad := set_byte(opad, i, kb # 92);
    END LOOP;
    RETURN encode(
        sha256(opad || sha256(ipad || convert_to(COALESCE(message_text, ''), 'UTF8'))),
        'hex'
    );
END;
$$;
REVOKE ALL ON FUNCTION rls_internal.hmac_sha256_hex(text, text) FROM PUBLIC;

CREATE OR REPLACE FUNCTION rls_internal.verify_rls_signature()
RETURNS boolean
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, rls_internal, public
AS $$
DECLARE
    secret_val text;
    provided_sig text;
    canonical text;
    expected_sig text;
BEGIN
    provided_sig := NULLIF(current_setting('app.current_context_sig', true), '');
    IF provided_sig IS NULL THEN
        RETURN false;
    END IF;

    SELECT signing_secret INTO secret_val
    FROM rls_internal.context_keys
    WHERE id = 1;

    IF secret_val IS NULL OR secret_val = '' THEN
        RETURN false;
    END IF;

    canonical := COALESCE(NULLIF(current_setting('app.current_tenant_id', true), ''), '')
        || '|' || COALESCE(NULLIF(current_setting('app.current_user_id', true), ''), '')
        || '|' || lower(COALESCE(current_setting('app.current_user_email', true), ''))
        || '|' || pg_backend_pid()::text
        || '|' || to_char(transaction_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"');

    expected_sig := rls_internal.hmac_sha256_hex(secret_val, canonical);
    RETURN decode(provided_sig, 'hex') = decode(expected_sig, 'hex');
EXCEPTION WHEN OTHERS THEN
    RETURN false;
END;
$$;
REVOKE ALL ON FUNCTION rls_internal.verify_rls_signature() FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.talenttrace_bind_rls_context(
    p_tenant_id uuid,
    p_user_id uuid,
    p_user_email text,
    p_signature text
)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, rls_internal, public
AS $$
DECLARE
    secret_val text;
    norm_email text := lower(COALESCE(p_user_email, ''));
    canonical text;
    expected_sig text;
    sig_valid boolean := false;
BEGIN
    SELECT signing_secret INTO secret_val
    FROM rls_internal.context_keys
    WHERE id = 1;

    IF secret_val IS NULL OR secret_val = '' THEN
        RAISE EXCEPTION 'RLS context signing key is not provisioned.'
            USING ERRCODE = '42501';
    END IF;

    canonical := COALESCE(p_tenant_id::text, '')
        || '|' || COALESCE(p_user_id::text, '')
        || '|' || norm_email
        || '|' || pg_backend_pid()::text
        || '|' || to_char(transaction_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"');

    expected_sig := rls_internal.hmac_sha256_hex(secret_val, canonical);

    BEGIN
        sig_valid := p_signature IS NOT NULL
            AND decode(p_signature, 'hex') = decode(expected_sig, 'hex');
    EXCEPTION WHEN invalid_parameter_value THEN
        sig_valid := false;
    END;

    IF NOT sig_valid THEN
        RAISE EXCEPTION 'Invalid cryptographic RLS context signature.'
            USING ERRCODE = '42501';
    END IF;

    PERFORM set_config('app.current_tenant_id', COALESCE(p_tenant_id::text, ''), true);
    PERFORM set_config('app.current_user_id', COALESCE(p_user_id::text, ''), true);
    PERFORM set_config('app.current_user_email', norm_email, true);
    PERFORM set_config('app.current_context_sig', lower(p_signature), true);
END;
$$;

CREATE OR REPLACE FUNCTION public.talenttrace_current_tenant_id()
RETURNS uuid
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, rls_internal, public
AS $$
DECLARE
    raw_val text;
BEGIN
    IF NOT rls_internal.verify_rls_signature() THEN
        RETURN NULL;
    END IF;
    raw_val := NULLIF(current_setting('app.current_tenant_id', true), '');
    IF raw_val IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN raw_val::uuid;
EXCEPTION WHEN invalid_text_representation THEN
    RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION public.talenttrace_current_user_id()
RETURNS uuid
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, rls_internal, public
AS $$
DECLARE
    raw_val text;
BEGIN
    IF NOT rls_internal.verify_rls_signature() THEN
        RETURN NULL;
    END IF;
    raw_val := NULLIF(current_setting('app.current_user_id', true), '');
    IF raw_val IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN raw_val::uuid;
EXCEPTION WHEN invalid_text_representation THEN
    RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION public.talenttrace_current_user_email()
RETURNS text
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, rls_internal, public
AS $$
BEGIN
    IF NOT rls_internal.verify_rls_signature() THEN
        RETURN NULL;
    END IF;
    RETURN NULLIF(lower(COALESCE(current_setting('app.current_user_email', true), '')), '');
END;
$$;
"""


REVERT_FUNCTIONS_SQL = """
DROP FUNCTION IF EXISTS public.talenttrace_bind_rls_context(uuid, uuid, text, text);
DROP FUNCTION IF EXISTS rls_internal.verify_rls_signature();
DROP FUNCTION IF EXISTS rls_internal.hmac_sha256_hex(text, text);
DROP TABLE IF EXISTS rls_internal.context_keys;
DROP SCHEMA IF EXISTS rls_internal;

CREATE OR REPLACE FUNCTION public.talenttrace_current_tenant_id()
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

CREATE OR REPLACE FUNCTION public.talenttrace_current_user_id()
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

CREATE OR REPLACE FUNCTION public.talenttrace_current_user_email()
RETURNS text AS $$
BEGIN
    RETURN NULLIF(lower(COALESCE(current_setting('app.current_user_email', true), '')), '');
END;
$$ LANGUAGE plpgsql STABLE;
"""


def _apply_signed_rls_trust(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        cursor.execute(SIGNED_CONTEXT_FUNCTIONS_SQL)
        cursor.execute(
            """
            INSERT INTO rls_internal.context_keys (id, signing_secret, rotated_at)
            VALUES (1, %s, now())
            ON CONFLICT (id) DO UPDATE
                SET signing_secret = EXCLUDED.signing_secret,
                    rotated_at = now();
            """,
            [settings.RLS_CONTEXT_SIGNING_KEY],
        )


def _revert_signed_rls_trust(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return

    with schema_editor.connection.cursor() as cursor:
        cursor.execute(REVERT_FUNCTIONS_SQL)


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0003_relational_integrity_and_rls"),
    ]

    operations = [
        migrations.RunPython(
            _apply_signed_rls_trust,
            _revert_signed_rls_trust,
        ),
    ]
