"""Authenticated token encryption and signed OAuth state helpers derived from SECRET_KEY."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from django.conf import settings
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner

_STATE_SIGNER = TimestampSigner(salt="talenttrace-github-oauth-v1")


def _derive_keys() -> tuple[bytes, bytes]:
    master = settings.SECRET_KEY.encode("utf-8")
    enc_key = hashlib.sha256(master + b":github-token-enc").digest()
    mac_key = hashlib.sha256(master + b":github-token-mac").digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks: list[bytes] = []
    counter = 0
    while sum(len(b) for b in blocks) < length:
        blocks.append(
            hmac.new(
                enc_key,
                nonce + counter.to_bytes(4, "big"),
                hashlib.sha256,
            ).digest()
        )
        counter += 1
    return b"".join(blocks)[:length]


def encrypt_token(plaintext: str) -> str:
    """Encrypt-then-MAC using HMAC-SHA256 CTR stream; never returns plaintext."""
    if not plaintext:
        return ""
    enc_key, mac_key = _derive_keys()
    nonce = secrets.token_bytes(16)
    pt = plaintext.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, stream))
    tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + ct + tag).decode("ascii")


def decrypt_token(token_blob: str) -> str:
    if not token_blob:
        return ""
    enc_key, mac_key = _derive_keys()
    raw = base64.urlsafe_b64decode(token_blob.encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Invalid encrypted token format.")
    nonce, ct, tag = raw[:16], raw[16:-32], raw[-32:]
    expected_tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Encrypted token authentication failed.")
    stream = _keystream(enc_key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    return pt.decode("utf-8")


def sign_oauth_state(user_id: str, institution_id: str) -> str:
    nonce = secrets.token_urlsafe(12)
    return _STATE_SIGNER.sign(f"{user_id}:{institution_id}:{nonce}")


def extract_oauth_state_nonce(
    state_token: str, user_id: str, institution_id: str, max_age: int = 600
) -> str | None:
    try:
        raw = _STATE_SIGNER.unsign(state_token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None
    parts = raw.split(":", 2)
    if len(parts) == 3 and parts[0] == str(user_id) and parts[1] == str(institution_id):
        return parts[2]
    return None


def verify_oauth_state(state_token: str, user_id: str, institution_id: str, max_age: int = 600) -> bool:
    return extract_oauth_state_nonce(state_token, user_id, institution_id, max_age=max_age) is not None
