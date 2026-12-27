"""Enterprise OIDC/SAML SSO endpoints and tenant-scoped real-time SSE + polling stream."""

from __future__ import annotations

from datetime import timedelta
import json

from django.contrib.auth import get_user_model, login, logout
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.mfa import record_user_session
from audit.models import AuditEvent
from integrations.crypto import decrypt_token, encrypt_token
from notifications.models import Notification
from tenants.models import Institution, InstitutionMembership, MembershipRole, MembershipStatus, SSOIdentityProvider, SSOStateNonce
from tenants.permissions import HasPermissionCode
from tenants.rls import db_tenant_context, set_db_user_context
from tenants.scoping import TenantScopedViewMixin

from .sso import (
    build_oidc_authorize_url,
    build_saml_redirect_url,
    is_email_domain_allowed,
    parse_and_validate_saml_response,
    sign_sso_state,
    validate_oidc_id_token_claims,
    verify_sso_state_token,
)

User = get_user_model()


class SSOIdentityProviderSerializer(serializers.ModelSerializer):
    client_secret = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = SSOIdentityProvider
        fields = (
            "id",
            "institution",
            "protocol",
            "provider_name",
            "issuer_url",
            "client_id",
            "client_secret",
            "authorization_endpoint",
            "token_endpoint",
            "jwks_uri",
            "saml_entity_id",
            "saml_sso_url",
            "saml_x509_cert_pem",
            "allowed_email_domains",
            "jit_provisioning_enabled",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "institution", "created_at", "updated_at")

    def create(self, validated_data):
        raw_secret = validated_data.pop("client_secret", "")
        if raw_secret:
            validated_data["client_secret_encrypted"] = encrypt_token(raw_secret)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        raw_secret = validated_data.pop("client_secret", None)
        if raw_secret:
            validated_data["client_secret_encrypted"] = encrypt_token(raw_secret)
        return super().update(instance, validated_data)


class SSOProviderListCreateView(TenantScopedViewMixin, APIView):
    permission_by_method = {
        "GET": "institution.settings.view",
        "POST": "institution.membership.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = SSOIdentityProviderSerializer

    @extend_schema(operation_id="v1_sso_providers_list")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = SSOIdentityProvider.objects.filter(institution_id=membership.institution_id)
        return Response(SSOIdentityProviderSerializer(qs, many=True).data)

    @extend_schema(operation_id="v1_sso_providers_create")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        ser = SSOIdentityProviderSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save(institution=membership.institution)
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="sso.provider_created",
            entity_type="SSOIdentityProvider",
            entity_id=str(obj.id),
            summary=f"Configured {obj.protocol.upper()} SSO provider '{obj.provider_name}'",
        )
        return Response(SSOIdentityProviderSerializer(obj).data, status=status.HTTP_201_CREATED)


class SSOAuthorizeView(APIView):
    """Generates OIDC or SAML authorization redirect URL + single-use replay-protected state."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_sso_authorize")
    def get(self, request, institution_id):
        inst = get_object_or_404(Institution, id=institution_id, is_active=True)
        provider_id = request.query_params.get("provider_id")
        with db_tenant_context(inst.id):
            qs = SSOIdentityProvider.objects.filter(institution=inst, is_active=True)
            provider = qs.filter(id=provider_id).first() if provider_id else qs.first()
            if provider is None:
                return Response(
                    {"detail": "No active SSO identity provider configured for this institution."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            state, nonce_hash = sign_sso_state(institution_id=str(inst.id), provider_id=str(provider.id))
            SSOStateNonce.objects.create(
                institution=inst,
                provider=provider,
                nonce_hash=nonce_hash,
                expires_at=timezone.now() + timedelta(minutes=10),
            )
            redirect_uri = request.query_params.get(
                "redirect_uri", "http://localhost:3000/login"
            )
            try:
                if provider.protocol == SSOIdentityProvider.Protocol.OIDC:
                    url = build_oidc_authorize_url(
                        provider, state=state, nonce_hash=nonce_hash, redirect_uri=redirect_uri
                    )
                else:
                    url = build_saml_redirect_url(provider, state=state, acs_url=redirect_uri)
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            return Response(
                {
                    "provider_id": str(provider.id),
                    "protocol": provider.protocol,
                    "authorize_url": url,
                    "state": state,
                }
            )


class SSOCallbackView(APIView):
    """Validates OIDC ID token or SAML assertion strictly against server membership; rejects forged roles."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_sso_callback")
    def post(self, request, institution_id):
        inst = get_object_or_404(Institution, id=institution_id, is_active=True)
        state = (request.data.get("state") or "").strip()
        parsed = verify_sso_state_token(state, institution_id=str(inst.id))
        if parsed is None:
            raise PermissionDenied("Invalid or expired SSO state token.")
        provider_id, nonce_hash = parsed

        with db_tenant_context(inst.id):
            nonce_row = SSOStateNonce.objects.filter(
                institution=inst, provider_id=provider_id, nonce_hash=nonce_hash
            ).first()
            now = timezone.now()
            if nonce_row is None or nonce_row.consumed_at is not None or nonce_row.expires_at < now:
                raise PermissionDenied("SSO state nonce has expired or already been consumed.")
            nonce_row.consumed_at = now
            nonce_row.save(update_fields=["consumed_at"])

            provider = get_object_or_404(
                SSOIdentityProvider, id=provider_id, institution=inst, is_active=True
            )

            try:
                if provider.protocol == SSOIdentityProvider.Protocol.OIDC:
                    id_token = (request.data.get("id_token") or "").strip()
                    secret = (
                        decrypt_token(provider.client_secret_encrypted)
                        if provider.client_secret_encrypted
                        else ""
                    )
                    claims = validate_oidc_id_token_claims(
                        id_token=id_token,
                        provider=provider,
                        expected_nonce_hash=nonce_hash,
                        hs256_secret=secret,
                    )
                    email = str(claims["email"]).strip().lower()
                else:
                    saml_b64 = (request.data.get("SAMLResponse") or "").strip()
                    claims = parse_and_validate_saml_response(
                        saml_response_b64=saml_b64, provider=provider
                    )
                    email = str(claims["email"]).strip().lower()
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

            if not is_email_domain_allowed(email, provider.allowed_email_domains):
                raise PermissionDenied("Email domain is not permitted by institutional SSO policy.")

            user = User.objects.filter(email=email).first()
            if user is None:
                if not provider.jit_provisioning_enabled:
                    raise PermissionDenied("User does not exist and JIT provisioning is disabled.")
                user = User.objects.create_user(email=email, password=None)
                membership = InstitutionMembership.objects.create(
                    institution=inst,
                    user=user,
                    role=MembershipRole.STUDENT,  # Server-enforced least-privilege default; never trust client role
                    status=MembershipStatus.ACTIVE,
                    is_active=True,
                )
            else:
                membership = (
                    InstitutionMembership.objects.active()
                    .filter(institution=inst, user=user)
                    .first()
                )
                if membership is None:
                    raise PermissionDenied("Active institutional membership required for SSO login.")

            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            record_user_session(request, user)
            set_db_user_context(user_id=user.id, user_email=user.email)
            AuditEvent.record(
                institution=inst,
                actor=user,
                action="sso.login_succeeded",
                entity_type="SSOIdentityProvider",
                entity_id=str(provider.id),
                summary=f"Authenticated via {provider.protocol.upper()} SSO provider '{provider.provider_name}'",
            )
            return Response(
                {
                    "authenticated": True,
                    "email": user.email,
                    "institution_id": str(inst.id),
                    "role": membership.role,
                    "protocol": provider.protocol,
                }
            )


class SSOLogoutView(TenantScopedViewMixin, APIView):
    """Terminates the active SSO session, marks session record revoked, and emits AuditEvent."""

    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v1_sso_logout")
    def post(self, request, institution_id):
        from accounts.mfa import hash_session_key
        from accounts.models import UserSession

        membership = self.get_verified_membership()
        if request.session.session_key:
            UserSession.objects.filter(
                user=request.user,
                session_key_hash=hash_session_key(request.session.session_key),
                revoked_at__isnull=True,
            ).update(revoked_at=timezone.now())
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="sso.logout",
            entity_type="InstitutionMembership",
            entity_id=str(membership.id),
            summary="Ended SSO session and revoked session token",
        )
        logout(request)
        return Response({"logged_out": True}, status=status.HTTP_200_OK)


class TenantEventStreamView(TenantScopedViewMixin, APIView):
    """Authenticated tenant-scoped Server-Sent Events (SSE) endpoint & polling snapshot."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("dashboard.view")]

    @extend_schema(operation_id="v1_tenants_events_stream")
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        notifs = list(
            Notification.objects.filter(
                institution_id=membership.institution_id,
                recipient=request.user,
            )[:10]
        )
        events_payload = [
            {
                "id": str(n.id),
                "category": n.category,
                "title": n.title,
                "body": n.body,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifs
        ]

        if request.query_params.get("mode") == "poll":
            return Response(
                {
                    "institution_id": str(membership.institution_id),
                    "role": membership.role,
                    "server_time": timezone.now().isoformat(),
                    "events": events_payload,
                }
            )

        def stream():
            init_data = json.dumps(
                {
                    "type": "snapshot",
                    "institution_id": str(membership.institution_id),
                    "role": membership.role,
                    "events": events_payload,
                }
            )
            yield f"event: snapshot\ndata: {init_data}\n\n"
            heartbeat = json.dumps({"ts": timezone.now().isoformat()})
            yield f"event: heartbeat\ndata: {heartbeat}\n\n"

        resp = StreamingHttpResponse(stream(), content_type="text/event-stream")
        resp["Cache-Control"] = "no-cache"
        resp["X-Accel-Buffering"] = "no"
        return resp
