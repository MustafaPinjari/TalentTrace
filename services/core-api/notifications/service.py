"""Notification dispatcher honoring user preferences, idempotency, and SMTP configuration."""

from __future__ import annotations

from django.conf import settings
from django.core.mail import get_connection, EmailMessage
from django.db import IntegrityError
from django.utils import timezone

from .models import Notification, NotificationPreference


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
) -> Notification | None:
    """Creates idempotent in-app notification and sends email only when SMTP is configured."""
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
    if prefs.email_enabled:
        if (settings.EMAIL_HOST or "").strip():
            try:
                conn = get_connection(
                    backend="django.core.mail.backends.smtp.EmailBackend",
                    host=settings.EMAIL_HOST,
                    port=settings.EMAIL_PORT,
                    username=settings.EMAIL_HOST_USER,
                    password=settings.EMAIL_HOST_PASSWORD,
                    use_tls=settings.EMAIL_USE_TLS,
                    timeout=5,
                )
                msg = EmailMessage(
                    subject=f"[TalentTrace] {title}",
                    body=body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[recipient.email],
                    connection=conn,
                )
                msg.send(fail_silently=False)
                email_status = f"sent_{timezone.now().strftime('%Y%m%d')}"
            except Exception:
                email_status = "smtp_error"
        else:
            email_status = "skipped_unconfigured"

    try:
        return Notification.objects.create(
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
