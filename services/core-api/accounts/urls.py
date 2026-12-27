from django.urls import path

from .views import (
    AcceptInstitutionInvitationView,
    CsrfCookieView,
    CurrentUserProfileView,
    EmailLoginView,
    LogoutView,
    MfaDisableView,
    MfaStatusAndSetupView,
    MfaVerifySetupView,
    PasswordRecoveryRequestView,
    UserSessionInventoryView,
    UserSessionRevokeView,
    WebAuthnOptionsView,
    WebAuthnVerifyView,
)

app_name = "accounts"

urlpatterns = [
    path("csrf/", CsrfCookieView.as_view(), name="csrf"),
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", CurrentUserProfileView.as_view(), name="me"),
    path("mfa/", MfaStatusAndSetupView.as_view(), name="mfa-setup"),
    path("mfa/verify/", MfaVerifySetupView.as_view(), name="mfa-verify"),
    path("mfa/disable/", MfaDisableView.as_view(), name="mfa-disable"),
    path("webauthn/options/", WebAuthnOptionsView.as_view(), name="webauthn-options"),
    path("webauthn/verify/", WebAuthnVerifyView.as_view(), name="webauthn-verify"),
    path("sessions/", UserSessionInventoryView.as_view(), name="session-list"),
    path("sessions/<uuid:session_id>/revoke/", UserSessionRevokeView.as_view(), name="session-revoke"),
    path("invitations/accept/", AcceptInstitutionInvitationView.as_view(), name="invitation-accept"),
    path("password-reset/", PasswordRecoveryRequestView.as_view(), name="password-reset"),
]
