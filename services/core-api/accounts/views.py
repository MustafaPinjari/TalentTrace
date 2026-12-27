import base64
from datetime import timedelta
import secrets

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from audit.models import AuditEvent
from tenants.models import InstitutionInvitation, InstitutionMembership
from tenants.rls import db_tenant_context, db_user_context, set_db_user_context

from .mfa import (
    build_otpauth_uri,
    build_webauthn_options,
    decrypt_mfa_secret,
    encrypt_mfa_secret,
    generate_recovery_codes,
    generate_totp_secret,
    hash_recovery_code,
    hash_session_key,
    record_user_session,
    verify_totp_code,
)
from .models import MFADevice, MFARecoveryCode, User, UserManager, UserSession, WebAuthnChallenge
from .serializers import (
    LoginSerializer,
    MFADeviceSummarySerializer,
    MembershipSummarySerializer,
    UserProfileSerializer,
    UserSessionSerializer,
)


def _record_auth_audit(user, action: str, summary: str) -> None:
    """Logs auth security events per active institution without storing secrets/tokens."""
    if user is None:
        return
    with db_user_context(user_id=user.id, user_email=user.email):
        institutions = list(
            {
                m.institution_id: m.institution
                for m in InstitutionMembership.objects.active()
                .select_related("institution")
                .filter(user=user)
            }.values()
        )
    for inst in institutions:
        with db_tenant_context(inst.id, user_id=user.id, user_email=user.email):
            AuditEvent.record(
                institution=inst,
                actor=user,
                actor_type=AuditEvent.ActorType.USER,
                action=action,
                entity_type="User",
                entity_id=str(user.id),
                summary=summary,
            )


class DetailResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class CsrfCookieView(APIView):
    """Issues a CSRF cookie for browser SPA session authentication."""

    permission_classes = [AllowAny]
    serializer_class = DetailResponseSerializer

    @method_decorator(ensure_csrf_cookie)
    @extend_schema(responses={200: DetailResponseSerializer})
    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


class LoginRateThrottle(ScopedRateThrottle):
    """Brute-force throttle reading the active 'login' rate dynamically."""

    def get_rate(self):
        from django.conf import settings as dj_settings

        rates = dj_settings.REST_FRAMEWORK.get("DEFAULT_THROTTLE_RATES", {})
        return rates.get(self.scope, "15/min")


class EmailLoginView(APIView):
    """Email-and-password session authentication endpoint with brute-force throttling."""

    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]
    throttle_scope = "login"
    serializer_class = LoginSerializer

    @extend_schema(
        request=LoginSerializer,
        responses={200: UserProfileSerializer},
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = UserManager.normalize_email(serializer.validated_data["email"])
        password = serializer.validated_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is None or not user.is_active:
            target = User.objects.filter(email=email).first()
            _record_auth_audit(
                target,
                "account.login_failed",
                "Rejected invalid or inactive authentication attempt.",
            )
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        verified_totp = list(
            user.mfa_devices.filter(device_type=MFADevice.DeviceType.TOTP, is_verified=True)
        )
        if verified_totp:
            otp_code = (serializer.validated_data.get("otp_code") or "").strip()
            rec_code = (serializer.validated_data.get("recovery_code") or "").strip()
            mfa_ok = False
            if otp_code:
                for dev in verified_totp:
                    if dev.secret_encrypted and verify_totp_code(decrypt_mfa_secret(dev.secret_encrypted), otp_code):
                        dev.last_used_at = timezone.now()
                        dev.save(update_fields=["last_used_at"])
                        mfa_ok = True
                        break
            elif rec_code:
                code_hash = hash_recovery_code(rec_code)
                row = MFARecoveryCode.objects.filter(
                    user=user, code_hash=code_hash, consumed_at__isnull=True
                ).first()
                if row is not None:
                    row.consumed_at = timezone.now()
                    row.save(update_fields=["consumed_at"])
                    mfa_ok = True
            if not mfa_ok:
                _record_auth_audit(user, "account.mfa_challenge_required", "Password verified; MFA challenge pending/failed.")
                return Response(
                    {
                        "detail": "Multi-factor authentication verification code required.",
                        "mfa_required": True,
                        "methods": ["totp", "recovery_code"],
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

        login(request, user)
        record_user_session(request, user)
        _record_auth_audit(
            user,
            "account.login_succeeded",
            "Authenticated interactive session.",
        )
        set_db_user_context(user_id=user.id, user_email=user.email)
        return Response(
            UserProfileSerializer(user).data,
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DetailResponseSerializer

    @extend_schema(
        request=None,
        responses={200: DetailResponseSerializer},
    )
    def post(self, request):
        skey = request.session.session_key or ""
        if skey:
            UserSession.objects.filter(
                user=request.user,
                session_key_hash=hash_session_key(skey),
            ).update(is_revoked=True, revoked_at=timezone.now())
        _record_auth_audit(
            request.user,
            "account.logout",
            "Terminated authenticated session.",
        )
        logout(request)
        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class CurrentUserProfileView(APIView):
    """Returns and updates the authenticated user's profile."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get(self, request):
        set_db_user_context(user_id=request.user.id, user_email=request.user.email)
        return Response(self.serializer_class(request.user).data)

    def patch(self, request):
        set_db_user_context(user_id=request.user.id, user_email=request.user.email)
        serializer = self.serializer_class(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MfaRateThrottle(ScopedRateThrottle):
    def get_rate(self):
        from django.conf import settings as dj_settings

        return dj_settings.REST_FRAMEWORK.get("DEFAULT_THROTTLE_RATES", {}).get(self.scope, "10/min")


class MfaStatusAndSetupView(APIView):
    """Lists MFA devices or initializes TOTP authenticator enrollment + one-time recovery codes."""

    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v1_accounts_mfa_status")
    def get(self, request):
        devices = request.user.mfa_devices.all()
        remaining_recovery = request.user.mfa_recovery_codes.filter(consumed_at__isnull=True).count()
        return Response(
            {
                "mfa_enabled": devices.filter(is_verified=True).exists(),
                "devices": MFADeviceSummarySerializer(devices, many=True).data,
                "remaining_recovery_codes": remaining_recovery,
            }
        )

    @extend_schema(operation_id="v1_accounts_mfa_setup")
    def post(self, request):
        label = (request.data.get("label") or "Authenticator App")[:120]
        secret = generate_totp_secret()
        request.user.mfa_devices.filter(device_type=MFADevice.DeviceType.TOTP, is_verified=False).delete()
        device = MFADevice.objects.create(
            user=request.user,
            device_type=MFADevice.DeviceType.TOTP,
            label=label,
            secret_encrypted=encrypt_mfa_secret(secret),
            is_verified=False,
        )
        raw_codes = generate_recovery_codes(8)
        MFARecoveryCode.objects.filter(user=request.user).delete()
        MFARecoveryCode.objects.bulk_create(
            [MFARecoveryCode(user=request.user, code_hash=hash_recovery_code(c)) for c in raw_codes]
        )
        return Response(
            {
                "device_id": str(device.id),
                "otpauth_uri": build_otpauth_uri(email=request.user.email, secret=secret),
                "manual_secret": secret,
                "recovery_codes": raw_codes,
                "note": "Recovery codes are shown once. Verify a 6-digit code to activate TOTP.",
            },
            status=status.HTTP_201_CREATED,
        )


class MfaVerifySetupView(APIView):
    """Confirms a TOTP 6-digit code to activate an enrolled MFA device."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [MfaRateThrottle]
    throttle_scope = "mfa"

    @extend_schema(operation_id="v1_accounts_mfa_verify")
    def post(self, request):
        code = (request.data.get("code") or "").strip()
        device = request.user.mfa_devices.filter(
            device_type=MFADevice.DeviceType.TOTP
        ).order_by("-created_at").first()
        if device is None or not device.secret_encrypted:
            return Response({"detail": "No TOTP enrollment pending."}, status=status.HTTP_404_NOT_FOUND)
        secret = decrypt_mfa_secret(device.secret_encrypted)
        if not verify_totp_code(secret, code):
            return Response({"detail": "Invalid authenticator verification code."}, status=status.HTTP_400_BAD_REQUEST)
        device.is_verified = True
        device.last_used_at = timezone.now()
        device.save(update_fields=["is_verified", "last_used_at"])
        _record_auth_audit(request.user, "account.mfa_enabled", f"Activated TOTP MFA device '{device.label}'.")
        return Response({"mfa_enabled": True, "device": MFADeviceSummarySerializer(device).data})


class MfaDisableView(APIView):
    """Disables MFA after verifying password or active OTP code."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [MfaRateThrottle]
    throttle_scope = "mfa"

    @extend_schema(operation_id="v1_accounts_mfa_disable")
    def post(self, request):
        password = request.data.get("password") or ""
        otp_code = (request.data.get("otp_code") or "").strip()
        authorized = bool(password and request.user.check_password(password))
        if not authorized and otp_code:
            for dev in request.user.mfa_devices.filter(device_type=MFADevice.DeviceType.TOTP, is_verified=True):
                if verify_totp_code(decrypt_mfa_secret(dev.secret_encrypted), otp_code):
                    authorized = True
                    break
        if not authorized:
            return Response(
                {"detail": "Valid account password or active OTP code is required to disable MFA."},
                status=status.HTTP_403_FORBIDDEN,
            )
        request.user.mfa_devices.all().delete()
        request.user.mfa_recovery_codes.all().delete()
        _record_auth_audit(request.user, "account.mfa_disabled", "Disabled all user MFA devices.")
        return Response({"mfa_enabled": False})


class WebAuthnOptionsView(APIView):
    """Generates WebAuthn/Passkey creation or assertion options with short-lived challenge."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [MfaRateThrottle]
    throttle_scope = "mfa"

    @extend_schema(operation_id="v1_accounts_webauthn_options")
    def post(self, request):
        purpose = (request.data.get("purpose") or "register").strip().lower()
        if purpose not in {"register", "assert"}:
            return Response({"detail": "purpose must be register or assert."}, status=status.HTTP_400_BAD_REQUEST)
        raw_challenge = secrets.token_bytes(32)
        challenge_b64 = base64.urlsafe_b64encode(raw_challenge).decode("ascii").rstrip("=")
        ch = WebAuthnChallenge.objects.create(
            user=request.user,
            challenge=challenge_b64,
            purpose=purpose,
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        existing_creds = list(
            request.user.mfa_devices.filter(
                device_type=MFADevice.DeviceType.WEBAUTHN, is_verified=True
            ).values_list("credential_id", flat=True)
        )
        options = build_webauthn_options(
            user=request.user,
            purpose=purpose,
            challenge_b64=challenge_b64,
            existing_credentials=existing_creds,
        )
        return Response({"challenge_id": str(ch.id), "options": options})


class WebAuthnVerifyView(APIView):
    """Verifies single-use WebAuthn challenge lifecycle and registers passkey credential metadata."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [MfaRateThrottle]
    throttle_scope = "mfa"

    @extend_schema(operation_id="v1_accounts_webauthn_verify")
    def post(self, request):
        challenge_id = request.data.get("challenge_id")
        credential_id = (request.data.get("credential_id") or "").strip()[:255]
        label = (request.data.get("label") or "Security Key / Passkey")[:120]
        if not challenge_id or not credential_id:
            return Response(
                {"detail": "challenge_id and credential_id are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ch = WebAuthnChallenge.objects.filter(id=challenge_id, user=request.user).first()
        now = timezone.now()
        if ch is None or ch.consumed_at is not None or ch.expires_at < now:
            return Response({"detail": "WebAuthn challenge is invalid or expired."}, status=status.HTTP_403_FORBIDDEN)
        ch.consumed_at = now
        ch.save(update_fields=["consumed_at"])

        dev, _ = MFADevice.objects.update_or_create(
            user=request.user,
            device_type=MFADevice.DeviceType.WEBAUTHN,
            credential_id=credential_id,
            defaults={
                "label": label,
                "public_key_jwk": request.data.get("public_key_jwk") or {},
                "is_verified": True,
                "last_used_at": now,
            },
        )
        _record_auth_audit(request.user, "account.webauthn_verified", f"Registered WebAuthn device '{label}'.")
        return Response({"verified": True, "device": MFADeviceSummarySerializer(dev).data})


class UserSessionInventoryView(APIView):
    """Lists tracked sessions or revokes all non-current sessions."""

    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v1_accounts_sessions_list")
    def get(self, request):
        if request.session.session_key:
            record_user_session(request, request.user)
        current_hash = hash_session_key(request.session.session_key or "")
        qs = request.user.tracked_sessions.all()[:25]
        return Response(UserSessionSerializer(qs, many=True, context={"current_session_hash": current_hash}).data)


class UserSessionRevokeView(APIView):
    """Revokes a tracked session by ID and deletes its underlying Django session row."""

    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v1_accounts_session_revoke")
    def post(self, request, session_id):
        sess = UserSession.objects.filter(id=session_id, user=request.user).first()
        if sess is None:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        sess.is_revoked = True
        sess.revoked_at = timezone.now()
        sess.save(update_fields=["is_revoked", "revoked_at"])

        # Remove matching Django DB session keys without deleting current session unless requested
        for dj_sess in Session.objects.all():
            if hash_session_key(dj_sess.session_key) == sess.session_key_hash:
                dj_sess.delete()
        _record_auth_audit(
            request.user,
            "account.session_revoked",
            f"Revoked session {sess.session_key_prefix}...",
        )
        return Response(UserSessionSerializer(sess).data)


class AcceptInstitutionInvitationView(APIView):
    """Accepts a pending email-bound invitation token for the authenticated user."""

    permission_classes = [IsAuthenticated]
    serializer_class = MembershipSummarySerializer

    @extend_schema(operation_id="v1_accounts_invitation_accept")
    def post(self, request):
        raw_token = (request.data.get("token") or "").strip()
        if not raw_token:
            return Response({"detail": "Invitation token is required."}, status=status.HTTP_400_BAD_REQUEST)

        set_db_user_context(user_id=request.user.id, user_email=request.user.email)
        token_hash = InstitutionInvitation.hash_token(raw_token)
        inv = (
            InstitutionInvitation.objects.select_related("institution")
            .filter(token_hash=token_hash)
            .first()
        )
        if inv is None:
            return Response(
                {"detail": "Invitation token is invalid or unavailable for your account."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            membership = inv.accept(request.user)
        except DjangoValidationError as exc:
            return Response({"detail": str(exc.message if hasattr(exc, 'message') else exc)}, status=status.HTTP_400_BAD_REQUEST)

        with db_tenant_context(membership.institution_id, user_id=request.user.id, user_email=request.user.email):
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="membership.invitation_accepted",
                entity_type="InstitutionMembership",
                entity_id=str(membership.id),
                summary=f"Accepted invitation as {membership.role} for {membership.institution.code}",
            )
        return Response(MembershipSummarySerializer(membership).data, status=status.HTTP_200_OK)


class PasswordRecoveryRequestView(APIView):
    """Rate-limited password recovery boundary generating standard Django UID/token reset emails."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(operation_id="v1_accounts_password_recovery_request")
    def post(self, request):
        from notifications.service import send_templated_email

        email = (request.data.get("email") or "").strip().lower()
        email_status = "skipped_invalid_email"
        if email:
            user = User.objects.filter(email=email, is_active=True).first()
            email_status = "skipped_no_active_user"
            if user is not None:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = f"http://localhost:3000/login?uid={uid}&token={token}"
                try:
                    res = send_templated_email(
                        recipient_email=user.email,
                        subject="[TalentTrace] Password recovery request",
                        template_key="password_recovery",
                        context={
                            "title": "Password Recovery Instructions",
                            "body": "Use the one-time recovery link below to reset your TalentTrace password.",
                            "action_url": reset_url,
                        },
                    )
                    email_status = res["status"]
                except Exception as exc:
                    email_status = f"delivery_deferred:{exc.__class__.__name__}"

        return Response(
            {
                "detail": "If an active account matches this email, recovery instructions have been queued.",
                "email_status": email_status,
            },
            status=status.HTTP_200_OK,
        )
