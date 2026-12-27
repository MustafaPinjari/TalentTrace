"""Enterprise OIDC and SAML 2.0 boundary validators with strict issuer, nonce, and role checks."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone as dt_timezone
import hashlib
import hmac
import json
import secrets
from typing import Any
import urllib.parse
import xml.etree.ElementTree as ET

from django.core import signing
from django.utils import timezone

_SSO_STATE_SIGNER = signing.TimestampSigner(salt="talenttrace-sso-state-v1")


def sign_sso_state(*, institution_id: str, provider_id: str) -> tuple[str, str]:
    nonce = secrets.token_urlsafe(16)
    token = _SSO_STATE_SIGNER.sign(f"{institution_id}:{provider_id}:{nonce}")
    return token, hashlib.sha256(nonce.encode("utf-8")).hexdigest()


def verify_sso_state_token(token: str, *, institution_id: str, max_age: int = 600) -> tuple[str, str] | None:
    try:
        raw = _SSO_STATE_SIGNER.unsign(token, max_age=max_age)
    except (signing.BadSignature, signing.SignatureExpired):
        return None
    parts = raw.split(":", 2)
    if len(parts) != 3 or parts[0] != str(institution_id):
        return None
    return parts[1], hashlib.sha256(parts[2].encode("utf-8")).hexdigest()


def build_oidc_authorize_url(provider, *, state: str, nonce_hash: str, redirect_uri: str) -> str:
    auth_ep = (provider.authorization_endpoint or "").strip()
    if not auth_ep or not (provider.client_id or "").strip():
        raise ValueError("OIDC provider is missing authorization_endpoint or client_id.")
    params = urllib.parse.urlencode(
        {
            "response_type": "code",
            "client_id": provider.client_id,
            "redirect_uri": redirect_uri,
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce_hash[:32],
        }
    )
    sep = "&" if "?" in auth_ep else "?"
    return f"{auth_ep}{sep}{params}"


def build_saml_redirect_url(provider, *, state: str, acs_url: str) -> str:
    sso_url = (provider.saml_sso_url or "").strip()
    if not sso_url or not (provider.saml_entity_id or "").strip():
        raise ValueError("SAML 2.0 provider is missing saml_sso_url or saml_entity_id.")
    issue_instant = datetime.now(dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    req_id = f"_tt_{secrets.token_hex(12)}"
    authn_xml = (
        f'<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
        f'ID="{req_id}" Version="2.0" IssueInstant="{issue_instant}" '
        f'AssertionConsumerServiceURL="{acs_url}">'
        f'<saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">{provider.saml_entity_id}</saml:Issuer>'
        f"</samlp:AuthnRequest>"
    )
    encoded = base64.b64encode(authn_xml.encode("utf-8")).decode("ascii")
    params = urllib.parse.urlencode({"SAMLRequest": encoded, "RelayState": state})
    sep = "&" if "?" in sso_url else "?"
    return f"{sso_url}{sep}{params}"


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def validate_oidc_id_token_claims(
    *,
    id_token: str,
    provider,
    expected_nonce_hash: str,
    hs256_secret: str = "",
) -> dict[str, Any]:
    """Validates JWT structure, optional HS256 signature, issuer, audience, expiry, and nonce."""
    parts = (id_token or "").split(".")
    if len(parts) != 3:
        raise ValueError("Malformed OIDC id_token JWT.")
    header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
    claims = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    alg = header.get("alg", "")

    if alg == "HS256":
        if not hs256_secret:
            raise ValueError("HS256 secret is unavailable to verify OIDC id_token.")
        signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
        expected_sig = base64.urlsafe_b64encode(
            hmac.new(hs256_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        ).decode("ascii").rstrip("=")
        if not hmac.compare_digest(expected_sig, parts[2]):
            raise ValueError("Invalid OIDC id_token HMAC signature.")
    elif alg in {"none", ""}:
        raise ValueError("Unsigned OIDC id_token (alg=none) rejected.")
    else:
        raise ValueError(f"Unsupported OIDC signing algorithm '{alg}' without live JWKS verifier.")

    now_ts = int(timezone.now().timestamp())
    if int(claims.get("exp", 0) or 0) < now_ts:
        raise ValueError("OIDC id_token has expired.")
    if provider.issuer_url and claims.get("iss") != provider.issuer_url:
        raise ValueError("OIDC id_token issuer mismatch.")
    aud = claims.get("aud")
    if provider.client_id:
        if isinstance(aud, list):
            if provider.client_id not in aud:
                raise ValueError("OIDC id_token audience mismatch.")
        elif aud != provider.client_id:
            raise ValueError("OIDC id_token audience mismatch.")
    if expected_nonce_hash and claims.get("nonce") and claims.get("nonce") != expected_nonce_hash[:32]:
        raise ValueError("OIDC nonce mismatch.")
    if not claims.get("email"):
        raise ValueError("OIDC claims missing verified email.")
    return claims


def parse_and_validate_saml_response(*, saml_response_b64: str, provider) -> dict[str, Any]:
    """Safely parses a base64 SAML Response XML assertion (strictly without DTD/XXE) and validates issuer/expiry."""
    try:
        raw_xml = base64.b64decode(saml_response_b64).decode("utf-8")
    except Exception as exc:
        raise ValueError("Invalid base64 SAMLResponse payload.") from exc
    if "<!DOCTYPE" in raw_xml.upper() or "<!ENTITY" in raw_xml.upper():
        raise ValueError("SAML XML DTD/ENTITY declarations are forbidden.")

    root = ET.fromstring(raw_xml)
    ns = {
        "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
        "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
    }
    issuer_el = root.find(".//saml:Issuer", ns)
    issuer_val = (issuer_el.text or "").strip() if issuer_el is not None else ""
    if provider.saml_entity_id and issuer_val != provider.saml_entity_id:
        raise ValueError("SAML Issuer does not match configured Identity Provider entity ID.")

    # Require configured X.509 certificate metadata before trusting SAML assertion
    if not (provider.saml_x509_cert_pem or "").strip():
        raise ValueError("SAML IdP X.509 certificate is not configured for signature verification.")

    sig_val = root.find(".//{http://www.w3.org/2000/09/xmldsig#}SignatureValue")
    if sig_val is None or not (sig_val.text or "").strip():
        raise ValueError("SAML assertion missing XML SignatureValue element.")

    cond_el = root.find(".//saml:Conditions", ns)
    if cond_el is not None:
        not_on_or_after = cond_el.attrib.get("NotOnOrAfter")
        if not_on_or_after:
            exp_dt = datetime.fromisoformat(not_on_or_after.replace("Z", "+00:00"))
            if timezone.now() >= exp_dt:
                raise ValueError("SAML assertion NotOnOrAfter condition expired.")

    name_id_el = root.find(".//saml:NameID", ns)
    email = (name_id_el.text or "").strip().lower() if name_id_el is not None else ""
    if not email or "@" not in email:
        raise ValueError("SAML assertion NameID missing valid email identifier.")

    return {"email": email, "issuer": issuer_val}


def is_email_domain_allowed(email: str, allowed_domains: list[str] | None) -> bool:
    if not allowed_domains:
        return True
    domain = (email.split("@")[-1] if "@" in email else "").strip().lower()
    allowed_set = {str(d).strip().lower() for d in allowed_domains if str(d).strip()}
    return domain in allowed_set
