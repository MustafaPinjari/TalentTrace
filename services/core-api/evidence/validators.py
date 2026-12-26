"""Strict attachment validation and filename sanitization for TalentTrace Evidence Vault."""

from __future__ import annotations

import io
import os
from pathlib import PurePosixPath
import re
import zipfile

from django.core.exceptions import ValidationError

ALLOWED_EVIDENCE_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".md",
    ".txt",
    ".zip",
}
MAX_EVIDENCE_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_ZIP_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB anti-zip-bomb limit
MAX_ZIP_ENTRIES = 500

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f\\/:*?\"<>|]+")
_DISALLOWED_TEXT_SIGNATURES = (
    b"<!doctype html",
    b"<html",
    b"<script",
    b"<svg",
    b"<?php",
)


def sanitize_uploaded_filename(raw_name: str | None) -> str:
    """Strip path traversal, control characters, and unsafe separators from client filenames."""
    base = os.path.basename((raw_name or "").replace("\\", "/")).strip()
    cleaned = _CONTROL_CHARS_RE.sub("_", base).strip(". ")
    if not cleaned:
        return "attachment"
    if len(cleaned) > 200:
        stem, ext = os.path.splitext(cleaned)
        cleaned = f"{stem[: 200 - len(ext)]}{ext}"
    return cleaned


def _read_prefix_and_rewind(uploaded_file, num_bytes: int = 8192) -> bytes:
    file_obj = getattr(uploaded_file, "file", uploaded_file)
    pos = None
    try:
        if hasattr(file_obj, "tell"):
            try:
                pos = file_obj.tell()
            except (OSError, ValueError):
                pos = None
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        chunk = file_obj.read(num_bytes)
        if isinstance(chunk, str):
            chunk = chunk.encode("utf-8", errors="strict")
        return chunk
    finally:
        if hasattr(file_obj, "seek"):
            try:
                file_obj.seek(pos if pos is not None else 0)
            except (OSError, ValueError):
                pass


def _read_all_bytes_and_rewind(uploaded_file) -> bytes:
    file_obj = getattr(uploaded_file, "file", uploaded_file)
    pos = None
    try:
        if hasattr(file_obj, "tell"):
            try:
                pos = file_obj.tell()
            except (OSError, ValueError):
                pos = None
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        raw = file_obj.read()
        if isinstance(raw, str):
            raw = raw.encode("utf-8", errors="strict")
        return raw
    finally:
        if hasattr(file_obj, "seek"):
            try:
                file_obj.seek(pos if pos is not None else 0)
            except (OSError, ValueError):
                pass


def _validate_zip_archive(raw_bytes: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise ValidationError(
                    f"ZIP archive exceeds maximum entry limit ({MAX_ZIP_ENTRIES})."
                )
            total_uncompressed = 0
            for info in infos:
                norm = info.filename.replace("\\", "/")
                parts = PurePosixPath(norm).parts
                if norm.startswith("/") or ".." in parts:
                    raise ValidationError("ZIP archive contains unsafe path traversal entry.")
                total_uncompressed += max(0, info.file_size)
                if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                    raise ValidationError(
                        "ZIP archive exceeds maximum uncompressed size limit (25 MB)."
                    )
    except zipfile.BadZipFile as exc:
        raise ValidationError("Uploaded .zip file is corrupt or invalid.") from exc


def validate_evidence_attachment(uploaded_file) -> None:
    """Validate uploaded evidence attachments: extension, size, magic signature, and safe content."""
    if uploaded_file is None:
        return

    raw_name = getattr(uploaded_file, "name", "") or ""
    ext = os.path.splitext(raw_name)[1].lower()
    if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EVIDENCE_EXTENSIONS)}"
        )

    size = int(getattr(uploaded_file, "size", 0) or 0)
    if size <= 0:
        raise ValidationError("Evidence attachment must not be empty.")
    if size > MAX_EVIDENCE_FILE_BYTES:
        raise ValidationError("Evidence attachment exceeds the 5 MB limit.")

    header = _read_prefix_and_rewind(uploaded_file, 8192)
    if not header:
        raise ValidationError("Evidence attachment payload is unreadable or empty.")

    if ext == ".pdf":
        if not header.lstrip().startswith(b"%PDF-"):
            raise ValidationError("Uploaded .pdf file does not have a valid PDF signature.")
    elif ext == ".png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValidationError("Uploaded .png file does not have a valid PNG signature.")
    elif ext in {".jpg", ".jpeg"}:
        if not header.startswith(b"\xff\xd8\xff"):
            raise ValidationError("Uploaded JPEG file does not have a valid JPEG signature.")
    elif ext == ".zip":
        if not header.startswith((b"PK\x03\x04", b"PK\x05\x06")):
            raise ValidationError("Uploaded .zip file does not have a valid ZIP signature.")
        _validate_zip_archive(_read_all_bytes_and_rewind(uploaded_file))
    elif ext in {".txt", ".md"}:
        if b"\x00" in header or header.startswith((b"MZ", b"\x7fELF", b"#!/bin/", b"#!/usr/", b"%PDF-")):
            raise ValidationError("Binary or executable payload rejected for text/markdown upload.")
        lowered_head = header.lstrip()[:256].lower()
        if any(sig in lowered_head for sig in _DISALLOWED_TEXT_SIGNATURES):
            raise ValidationError("HTML or active script payloads are forbidden in text evidence.")
        try:
            _read_all_bytes_and_rewind(uploaded_file).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValidationError("Text/Markdown evidence must be valid UTF-8 text.") from exc
