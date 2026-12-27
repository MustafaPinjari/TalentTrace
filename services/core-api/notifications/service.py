"""Notification dispatcher honoring user preferences, idempotency, templates, and retry queueing."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import IntegrityError
from django.utils import timezone

from .models import Notification, NotificationPreference
from .templates import render_email_bundle


def send_templated_email(
    *,
    recipient_email: str,
    subject: str,
    template_key: str = "system",
    context: dict[str, Any] | None = None,
    notification_id: str | None = None,
    institution_id=None,
) -> dict[str, Any]:
    """Delivers one templated multipart email via configured SMTP without fabricating delivery."""
    if not (settings.EMAIL_HOST or "").strip():
        return {"delivered": False, "status": "skipped_unconfigured"}

    ctx = context or {}
    plain_text, html_body = render_email_bundle(
        template_key=template_key,
        title=ctx.get("title") or subject,
        body=ctx.get("body") or "",
        institution_name=ctx.get("institution_name") or "TalentTrace",
        action_url=ctx.get("action_url") or "",
        metadata=ctx.get("metadata"),
    )
    conn = get_connection(
        backend="django.core.mail.backends.smtp.EmailBackend",
        host=settings.EMAIL_HOST,
        port=settings.EMAIL_PORT,
        username=settings.EMAIL_HOST_USER,
        password=settings.EMAIL_HOST_PASSWORD,
        use_tls=settings.EMAIL_USE_TLS,
        timeout=5,
    )
    msg = EmailMultiAlternatives(
        subject=subject,
        body=plain_text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient_email],
        connection=conn,
    )
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=False)

    delivered_status = f"sent_{timezone.now().strftime('%Y%m%d')}"
    if notification_id:
        Notification.objects.filter(id=notification_id).update(email_status=delivered_status)
    return {"delivered": True, "status": delivered_status}


def dispatch_notification(
    *,
    institution,
    recipient,
    category: str,
    title: str,
    body: str,
    entity_type: str = "",
    entity_id: str = "",
    idempotency_key: str = "",
    action_url: str = "",
    metadata: dict[str, Any] | None = None,
) -> Notification | None:
    """Creates idempotent in-app notification and sends templated email with worker retry on SMTP failure."""
    if recipient is None:
        return None

    prefs, _ = NotificationPreference.objects.get_or_create(
        institution=institution,
        user=recipient,
    )
    category_enabled = {
        Notification.Category.ASSESSMENT: prefs.assessment_alerts,
        Notification.Category.VERIFICATION: prefs.verification_alerts,
        Notification.Category.INTERVIEW: prefs.interview_alerts,
        Notification.Category.OFFER: prefs.offer_alerts,
        Notification.Category.SYSTEM: True,
    }.get(category, True)

    if not prefs.in_app_enabled or not category_enabled:
        return None

    key = (idempotency_key or f"{category}:{entity_type}:{entity_id}:{title[:48]}").strip()[:128]
    existing = Notification.objects.filter(
        institution=institution,
        recipient=recipient,
        idempotency_key=key,
    ).first()
    if existing:
        return existing

    email_status = "disabled_by_user"
    should_enqueue_retry = False
    if prefs.email_enabled:
        if (settings.EMAIL_HOST or "").strip():
            try:
                res = send_templated_email(
                    recipient_email=recipient.email,
                    subject=f"[TalentTrace] {title}",
                    template_key=category,
                    context={
                        "title": title,
                        "body": body,
                        "institution_name": getattr(institution, "name", "TalentTrace"),
                        "action_url": action_url,
                        "metadata": metadata or {},
                    },
                )
                email_status = res["status"]
            except Exception:
                email_status = "smtp_error_queued_retry"
                should_enqueue_retry = True
        else:
            email_status = "skipped_unconfigured"

    try:
        notif = Notification.objects.create(
            institution=institution,
            recipient=recipient,
            category=category,
            title=title[:200],
            body=body,
            entity_type=entity_type[:64],
            entity_id=str(entity_id)[:64],
            idempotency_key=key,
            email_status=email_status,
        )
    except IntegrityError:
        return Notification.objects.filter(
            institution=institution,
            recipient=recipient,
            idempotency_key=key,
        ).first()

    if should_enqueue_retry:
        from ops.queue import enqueue_job

        enqueue_job(
            institution=institution,
            job_type="send_email",
            idempotency_key=f"email_retry:{notif.id}",
            payload={
                "recipient_email": recipient.email,
                "subject": f"[TalentTrace] {title}",
                "template_key": category,
                "notification_id": str(notif.id),
                "context": {
                    "title": title,
                    "body": body,
                    "institution_name": getattr(institution, "name", "TalentTrace"),
                    "action_url": action_url,
                    "metadata": metadata or {},
                },
            },
            created_by=recipient,
        )

    return notif
