"""RFC 6238 TOTP MFA, recovery codes, WebAuthn options/challenge lifecycle, and session helpers."""

from __future__ import annotations

import base64
from datetime import timedelta
import hashlib
import hmac
import secrets
import struct
import time
import urllib.parse

from django.conf import settings
from django.utils import timezone

from integrations.crypto import decrypt_token, encrypt_token


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def encrypt_mfa_secret(secret: str) -> str:
    return encrypt_token(secret)


def decrypt_mfa_secret(cipher_text: str) -> str:
    return decrypt_token(cipher_text)


def _normalize_b32(secret: str) -> bytes:
    cleaned = "".join(ch for ch in (secret or "").upper().strip() if ch.isalnum())
    pad = (-len(cleaned)) % 8
    return base64.b32decode(cleaned + ("=" * pad), casefold=True)


def compute_totp_code(secret: str, *, for_time: int | None = None, step: int = 30, digits: int = 6) -> str:
    ts = int(for_time if for_time is not None else time.time())
    counter = ts // step
    key = _normalize_b32(secret)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def verify_totp_code(secret: str, candidate: str, *, window: int = 1, step: int = 30) -> bool:
    cleaned = (candidate or "").strip().replace(" ", "")
    if not cleaned.isdigit() or len(cleaned) != 6:
        return False
    now_ts = int(time.time())
    for delta in range(-window, window + 1):
        expected = compute_totp_code(secret, for_time=now_ts + (delta * step), step=step)
        if hmac.compare_digest(expected, cleaned):
            return True
    return False


def build_otpauth_uri(*, email: str, secret: str) -> str:
    issuer = getattr(settings, "TOTP_ISSUER", "TalentTrace") or "TalentTrace"
    label = urllib.parse.quote(f"{issuer}:{email}")
    params = urllib.parse.urlencode(
        {"secret": secret, "issuer": issuer, "algorithm": "SHA1", "digits": 6, "period": 30}
    )
    return f"otpauth://totp/{label}?{params}"


def generate_recovery_codes(count: int = 8) -> list[str]:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    codes: list[str] = []
    for _ in range(count):
        left = "".join(secrets.choice(alphabet) for _ in range(4))
        right = "".join(secrets.choice(alphabet) for _ in range(4))
        codes.append(f"{left}-{right}")
    return codes


def hash_recovery_code(raw_code: str) -> str:
    normalized = (raw_code or "").upper().replace("-", "").replace(" ", "").strip()
    return hashlib.sha256(f"{settings.SECRET_KEY}:{normalized}".encode("utf-8")).hexdigest()


def hash_session_key(session_key: str) -> str:
    return hashlib.sha256((session_key or "").encode("utf-8")).hexdigest()


def mask_ip_address(remote_addr: str | None) -> str:
    addr = (remote_addr or "").strip()
    if not addr:
        return ""
    if "." in addr:
        parts = addr.split(".")
        return f"{parts[0]}.{parts[1]}.0.0/16" if len(parts) == 4 else "ipv4"
    if ":" in addr:
        parts = addr.split(":")
        return ":".join(parts[:3]) + "::/48"
    return "masked"


def build_webauthn_options(*, user, purpose: str, challenge_b64: str, existing_credentials: list[str]) -> dict:
    rp_id = getattr(settings, "WEBAUTHN_RP_ID", "localhost")
    rp_name = getattr(settings, "WEBAUTHN_RP_NAME", "TalentTrace")
    if purpose == "register":
        return {
            "rp": {"id": rp_id, "name": rp_name},
            "user": {
                "id": base64.urlsafe_b64encode(str(user.id).encode("utf-8")).decode("ascii").rstrip("="),
                "name": user.email,
                "displayName": user.get_display_name(),
            },
            "challenge": challenge_b64,
            "pubKeyCredParams": [
                {"type": "public-key", "alg": -7},
                {"type": "public-key", "alg": -257},
            ],
            "timeout": 60000,
            "attestation": "none",
            "authenticatorSelection": {
                "residentKey": "preferred",
                "userVerification": "preferred",
            },
        }
    return {
        "rpId": rp_id,
        "challenge": challenge_b64,
        "timeout": 60000,
        "userVerification": "preferred",
        "allowCredentials": [
            {"type": "public-key", "id": cid} for cid in existing_credentials if cid
        ],
    }


def record_user_session(request, user) -> None:
    """Upserts an inspectable session inventory row linked by SHA-256 session key hash."""
    from .models import UserSession

    if not request.session.session_key:
        request.session.save()
    skey = request.session.session_key
    if not skey:
        return
    key_hash = hash_session_key(skey)
    ua = (request.META.get("HTTP_USER_AGENT") or "")[:200]
    ip_prefix = mask_ip_address(request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR"))
    UserSession.objects.update_or_create(
        user=user,
        session_key_hash=key_hash,
        defaults={
            "session_key_prefix": skey[:8],
            "user_agent": ua,
            "ip_prefix": ip_prefix,
            "is_revoked": False,
            "revoked_at": None,
            "expires_at": timezone.now() + timedelta(seconds=int(getattr(settings, "SESSION_COOKIE_AGE", 28800))),
        },
    )
