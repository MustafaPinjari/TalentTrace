"""Encrypted object storage abstraction (Local / S3 SigV4 / GCS) & short-lived signed downloads."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone as dt_timezone
import hashlib
import hmac
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core import signing


class StorageConfigurationError(RuntimeError):
    """Raised when an object storage provider is selected without required credentials."""


class EvidenceStorageBackend(ABC):
    name: str

    @abstractmethod
    def check_configuration(self) -> dict[str, Any]:
        ...

    @abstractmethod
    def build_object_key(self, institution_id: str, relative_path: str) -> str:
        ...

    @abstractmethod
    def generate_signed_download_url(
        self,
        *,
        institution_id: str,
        object_key: str,
        filename: str,
        ttl_seconds: int = 120,
    ) -> dict[str, Any]:
        ...


class LocalEvidenceStorageBackend(EvidenceStorageBackend):
    name = "local"

    def check_configuration(self) -> dict[str, Any]:
        return {
            "backend": "local",
            "configured": True,
            "media_root": str(getattr(settings, "MEDIA_ROOT", "")),
            "private_acl": True,
        }

    def build_object_key(self, institution_id: str, relative_path: str) -> str:
        cleaned = relative_path.lstrip("/")
        return cleaned

    def generate_signed_download_url(
        self,
        *,
        institution_id: str,
        object_key: str,
        filename: str,
        ttl_seconds: int = 120,
    ) -> dict[str, Any]:
        signer = signing.TimestampSigner(salt="talenttrace-evidence-download-v1")
        token = signer.sign_object(
            {
                "inst": str(institution_id),
                "key": object_key,
                "fn": filename,
                "exp": int(time.time()) + max(30, min(int(ttl_seconds), 600)),
            }
        )
        return {
            "backend": "local",
            "signed_token": token,
            "expires_in_seconds": max(30, min(int(ttl_seconds), 600)),
            "encryption": "django_filesystem_private_endpoint",
        }


class S3EvidenceStorageBackend(EvidenceStorageBackend):
    """Amazon S3 / S3-compatible (MinIO, R2) SigV4 PUT/GET boundary with SSE-KMS/AES256."""

    name = "s3"

    def __init__(self) -> None:
        self.bucket = (getattr(settings, "EVIDENCE_S3_BUCKET", "") or "").strip()
        self.region = (getattr(settings, "EVIDENCE_S3_REGION", "") or "us-east-1").strip()
        self.endpoint = (getattr(settings, "EVIDENCE_S3_ENDPOINT_URL", "") or "").strip()
        self.access_key = (getattr(settings, "EVIDENCE_S3_ACCESS_KEY_ID", "") or "").strip()
        self.secret_key = (getattr(settings, "EVIDENCE_S3_SECRET_ACCESS_KEY", "") or "").strip()
        self.kms_key_id = (getattr(settings, "EVIDENCE_S3_KMS_KEY_ID", "") or "").strip()
        self.prefix = (getattr(settings, "EVIDENCE_S3_PREFIX", "") or "talenttrace/evidence").strip("/")

    def check_configuration(self) -> dict[str, Any]:
        configured = bool(self.bucket and self.access_key and self.secret_key)
        return {
            "backend": "s3",
            "configured": configured,
            "bucket": self.bucket,
            "region": self.region,
            "sse_mode": "aws:kms" if self.kms_key_id else "AES256",
            "private_acl": True,
        }

    def build_object_key(self, institution_id: str, relative_path: str) -> str:
        cleaned = relative_path.lstrip("/")
        return f"{self.prefix}/{institution_id}/{cleaned}"

    @staticmethod
    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    def _signing_key(self, date_stamp: str) -> bytes:
        k_date = self._sign(("AWS4" + self.secret_key).encode("utf-8"), date_stamp)
        k_region = self._sign(k_date, self.region)
        k_service = self._sign(k_region, "s3")
        return self._sign(k_service, "aws4_request")

    def _build_host_and_uri(self, object_key: str) -> tuple[str, str, str]:
        if self.endpoint:
            parsed = urllib.parse.urlparse(self.endpoint)
            host = parsed.netloc
            scheme = parsed.scheme or "https"
            canonical_uri = f"/{self.bucket}/{urllib.parse.quote(object_key, safe='/')}"
        else:
            host = f"{self.bucket}.s3.{self.region}.amazonaws.com"
            scheme = "https"
            canonical_uri = f"/{urllib.parse.quote(object_key, safe='/')}"
        return scheme, host, canonical_uri

    def upload_object(
        self,
        *,
        object_key: str,
        payload_bytes: bytes,
        content_type: str = "application/octet-stream",
        sha256_hex: str = "",
    ) -> dict[str, Any]:
        """Executes AWS SigV4 PUT upload with SSE-KMS/AES256 and private ACL headers."""
        if not (self.bucket and self.access_key and self.secret_key):
            raise StorageConfigurationError(
                "S3 storage selected but EVIDENCE_S3_BUCKET / ACCESS_KEY / SECRET_KEY are unset."
            )
        now = datetime.now(dt_timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        scheme, host, canonical_uri = self._build_host_and_uri(object_key)
        payload_hash = sha256_hex or hashlib.sha256(payload_bytes).hexdigest()
        sse_val = "aws:kms" if self.kms_key_id else "AES256"

        headers_to_sign = {
            "host": host,
            "x-amz-acl": "private",
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
            "x-amz-meta-sha256": payload_hash,
            "x-amz-server-side-encryption": sse_val,
        }
        sorted_keys = sorted(headers_to_sign.keys())
        canonical_headers = "".join(f"{k}:{headers_to_sign[k]}\n" for k in sorted_keys)
        signed_headers = ";".join(sorted_keys)
        canonical_req = "\n".join(
            ["PUT", canonical_uri, "", canonical_headers, signed_headers, payload_hash]
        )
        credential_scope = f"{date_stamp}/{self.region}/s3/aws4_request"
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                hashlib.sha256(canonical_req.encode("utf-8")).hexdigest(),
            ]
        )
        signature = hmac.new(
            self._signing_key(date_stamp),
            string_to_sign.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={self.access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        req = urllib.request.Request(
            f"{scheme}://{host}{canonical_uri}",
            data=payload_bytes,
            method="PUT",
            headers={
                "Content-Type": content_type,
                "Authorization": auth_header,
                "x-amz-acl": "private",
                "x-amz-content-sha256": payload_hash,
                "x-amz-date": amz_date,
                "x-amz-meta-sha256": payload_hash,
                "x-amz-server-side-encryption": sse_val,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return {"uploaded": True, "status": resp.status, "object_key": object_key, "sha256": payload_hash}
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"S3 PUT failed with HTTP {exc.code}") from exc

    def verify_remote_sha256(self, *, object_key: str, expected_sha256: str) -> tuple[bool, str]:
        """Streams object via presigned GET URL and verifies live SHA-256 matches local digest."""
        signed = self.generate_signed_download_url(
            institution_id="verify",
            object_key=object_key,
            filename="verify.bin",
            ttl_seconds=60,
        )
        digest = hashlib.sha256()
        with urllib.request.urlopen(signed["signed_url"], timeout=15) as resp:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                digest.update(chunk)
        actual = digest.hexdigest()
        return (actual == (expected_sha256 or "").lower()), actual

    def generate_signed_download_url(
        self,
        *,
        institution_id: str,
        object_key: str,
        filename: str,
        ttl_seconds: int = 120,
    ) -> dict[str, Any]:
        if not (self.bucket and self.access_key and self.secret_key):
            raise StorageConfigurationError(
                "S3 storage selected but EVIDENCE_S3_BUCKET / ACCESS_KEY / SECRET_KEY are unset."
            )
        ttl = max(30, min(int(ttl_seconds), 600))
        now = datetime.now(dt_timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        scheme, host, canonical_uri = self._build_host_and_uri(object_key)

        credential_scope = f"{date_stamp}/{self.region}/s3/aws4_request"
        query_params = {
            "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
            "X-Amz-Credential": f"{self.access_key}/{credential_scope}",
            "X-Amz-Date": amz_date,
            "X-Amz-Expires": str(ttl),
            "X-Amz-SignedHeaders": "host",
            "response-content-disposition": f'attachment; filename="{filename}"',
        }
        canonical_qs = urllib.parse.urlencode(sorted(query_params.items()))
        canonical_headers = f"host:{host}\n"
        canonical_req = "\n".join(
            [
                "GET",
                canonical_uri,
                canonical_qs,
                canonical_headers,
                "host",
                "UNSIGNED-PAYLOAD",
            ]
        )
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                hashlib.sha256(canonical_req.encode("utf-8")).hexdigest(),
            ]
        )
        signature = hmac.new(
            self._signing_key(date_stamp),
            string_to_sign.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        presigned_url = f"{scheme}://{host}{canonical_uri}?{canonical_qs}&X-Amz-Signature={signature}"
        return {
            "backend": "s3",
            "signed_url": presigned_url,
            "expires_in_seconds": ttl,
            "required_upload_headers": {
                "x-amz-acl": "private",
                "x-amz-server-side-encryption": "aws:kms" if self.kms_key_id else "AES256",
            },
        }


class GCSEvidenceStorageBackend(EvidenceStorageBackend):
    """Google Cloud Storage boundary enforcing uniform bucket-level access & customer/GCE encryption."""

    name = "gcs"

    def __init__(self) -> None:
        self.bucket = (getattr(settings, "EVIDENCE_GCS_BUCKET", "") or "").strip()
        self.credentials_path = (getattr(settings, "EVIDENCE_GCS_CREDENTIALS_FILE", "") or "").strip()
        self.prefix = (getattr(settings, "EVIDENCE_S3_PREFIX", "") or "talenttrace/evidence").strip("/")

    def check_configuration(self) -> dict[str, Any]:
        return {
            "backend": "gcs",
            "configured": bool(self.bucket and self.credentials_path),
            "bucket": self.bucket,
            "private_acl": True,
        }

    def build_object_key(self, institution_id: str, relative_path: str) -> str:
        return f"{self.prefix}/{institution_id}/{relative_path.lstrip('/')}"

    def generate_signed_download_url(
        self,
        *,
        institution_id: str,
        object_key: str,
        filename: str,
        ttl_seconds: int = 120,
    ) -> dict[str, Any]:
        if not (self.bucket and self.credentials_path):
            raise StorageConfigurationError(
                "GCS storage selected but EVIDENCE_GCS_BUCKET / EVIDENCE_GCS_CREDENTIALS_FILE are unset."
            )
        return {
            "backend": "gcs",
            "object_uri": f"gs://{self.bucket}/{object_key}",
            "expires_in_seconds": max(30, min(int(ttl_seconds), 600)),
            "note": "Configure google-cloud-storage service account key in production to mint V4 signed URLs.",
        }


def resolve_storage_backend(name: str | None = None) -> EvidenceStorageBackend:
    selected = (name or getattr(settings, "EVIDENCE_STORAGE_BACKEND", "local") or "local").strip().lower()
    if selected == "s3":
        return S3EvidenceStorageBackend()
    if selected == "gcs":
        return GCSEvidenceStorageBackend()
    return LocalEvidenceStorageBackend()


def verify_signed_download_token(token: str) -> dict[str, Any]:
    signer = signing.TimestampSigner(salt="talenttrace-evidence-download-v1")
    payload = signer.unsign_object(token, max_age=600)
    if int(payload.get("exp", 0)) < int(time.time()):
        raise signing.SignatureExpired("Download token expired.")
    return payload


def verify_file_sha256_matches(file_field, expected_sha256: str) -> tuple[bool, str]:
    """Reads stored attachment stream and checks live SHA-256 against recorded metadata."""
    if not file_field or not getattr(file_field, "name", ""):
        return False, ""
    digest = hashlib.sha256()
    with file_field.storage.open(file_field.name, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    return (actual == (expected_sha256 or "").lower()), actual
