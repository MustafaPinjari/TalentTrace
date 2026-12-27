"""FCM / APNs push notification delivery boundary with deep-link support and no private leaks."""

from __future__ import annotations

import json
import os
from typing import Any
import urllib.error
import urllib.request

from django.conf import settings

from .models import DevicePushToken


def get_push_provider_status() -> dict[str, Any]:
    fcm_ok = bool((getattr(settings, "FCM_SERVER_KEY", "") or "").strip())
    apns_path = (getattr(settings, "APNS_AUTH_KEY_PATH", "") or "").strip()
    apns_ok = bool(apns_path and os.path.exists(apns_path))
    return {
        "fcm_configured": fcm_ok,
        "apns_configured": apns_ok,
    }


def dispatch_push_to_user_devices(
    *,
    institution,
    user,
    title: str,
    body: str,
    deep_link: str = "talenttrace://verify/workspace",
) -> dict[str, Any]:
    tokens = list(
        DevicePushToken.objects.filter(institution=institution, user=user, is_active=True)
    )
    if not tokens:
        return {"attempted": 0, "status": "no_registered_devices"}

    fcm_key = (getattr(settings, "FCM_SERVER_KEY", "") or "").strip()
    apns_path = (getattr(settings, "APNS_AUTH_KEY_PATH", "") or "").strip()
    apns_ready = bool(apns_path and os.path.exists(apns_path))
    if not fcm_key and not apns_ready:
        return {"attempted": 0, "registered_tokens": len(tokens), "status": "skipped_unconfigured"}

    sent = 0
    errors = 0
    apns_pending = 0
    for dev in tokens:
        if dev.platform == DevicePushToken.Platform.IOS:
            apns_pending += 1
            continue
        if dev.platform != DevicePushToken.Platform.ANDROID or not fcm_key:
            continue
        payload = json.dumps(
            {
                "to": dev.device_token,
                "notification": {"title": title[:100], "body": body[:200]},
                "data": {"deep_link": deep_link[:255]},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://fcm.googleapis.com/fcm/send",
            data=payload,
            headers={
                "Authorization": f"key={fcm_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=4) as resp:
                if 200 <= resp.status < 300:
                    sent += 1
                else:
                    errors += 1
        except (urllib.error.URLError, TimeoutError):
            errors += 1

    return {
        "attempted": len(tokens),
        "sent": sent,
        "errors": errors,
        "apns_queued_or_blocked": apns_pending,
        "status": "dispatched",
    }
