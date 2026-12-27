import hashlib
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone


class MembershipRole(models.TextChoices):
    """Authoritative institution-scoped roles."""

    STUDENT = "student", "Student"
    TP_OFFICER = "tp_officer", "T&P Officer"
    RECRUITER = "recruiter", "Recruiter"
    UNIVERSITY_ADMIN = "university_admin", "University Admin"


class MembershipStatus(models.TextChoices):
    INVITED = "invited", "Invited"
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"
    REVOKED = "revoked", "Revoked"


class InvitationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACCEPTED = "accepted", "Accepted"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"


class Institution(models.Model):
    """Multi-tenant institutional boundary (university / college / campus)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=120, unique=True)
    code = models.CharField(max_length=32, unique=True)
    domain = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_institution"
        ordering = ["name"]

    def clean(self) -> None:
        super().clean()
        if self.code:
            self.code = self.code.strip().upper()
        if self.domain:
            self.domain = self.domain.strip().lower()

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class InstitutionMembershipQuerySet(models.QuerySet):
    """QuerySet helpers enforcing active and institution-scoped filtering."""

    def active(self):
        return self.filter(
            is_active=True,
            status=MembershipStatus.ACTIVE,
            institution__is_active=True,
            user__is_active=True,
        )

    def for_institution(self, institution: Institution | uuid.UUID):
        institution_id = (
            institution.id if isinstance(institution, Institution) else institution
        )
        return self.filter(institution_id=institution_id)

    def for_user(self, user):
        return self.filter(user=user)


class InstitutionMembership(models.Model):
    """Links a user to an institution with an institution-specific role and status."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="institution_memberships",
    )
    role = models.CharField(max_length=32, choices=MembershipRole.choices)
    status = models.CharField(
        max_length=24,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
    )
    is_active = models.BooleanField(default=True)
    is_recruiter_visible = models.BooleanField(
        default=False,
        help_text="Explicit opt-in flag allowing scoped recruiters within the tenant to view this record.",
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sent_institution_memberships",
    )
    joined_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = InstitutionMembershipQuerySet.as_manager()

    class Meta:
        db_table = "tenants_institution_membership"
        ordering = ["institution__name", "user__email"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "user"],
                name="uniq_institution_membership_user",
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "is_active", "status"],
                name="idx_membership_user_active",
            ),
            models.Index(
                fields=["institution", "role", "is_active"],
                name="idx_membership_inst_role",
            ),
        ]

    @property
    def is_effective(self) -> bool:
        return (
            self.is_active
            and self.status == MembershipStatus.ACTIVE
            and self.institution.is_active
            and self.user.is_active
        )

    def clean(self) -> None:
        super().clean()
        if self.status != MembershipStatus.ACTIVE and self.is_active:
            raise ValidationError(
                "Membership cannot have is_active=True when status is not active."
            )
        if self.status == MembershipStatus.ACTIVE and self.joined_at is None:
            self.joined_at = timezone.now()

    def deactivate(self, status: str = MembershipStatus.INACTIVE) -> None:
        if status not in {MembershipStatus.INACTIVE, MembershipStatus.REVOKED}:
            raise ValueError("Deactivation status must be inactive or revoked.")
        self.status = status
        self.is_active = False
        self.save(update_fields=["status", "is_active", "updated_at"])

    def activate(self) -> None:
        self.status = MembershipStatus.ACTIVE
        self.is_active = True
        if self.joined_at is None:
            self.joined_at = timezone.now()
        self.save(update_fields=["status", "is_active", "joined_at", "updated_at"])

    def __str__(self) -> str:
        return f"{self.user.email} @ {self.institution.code} [{self.role}:{self.status}]"


class InstitutionInvitation(models.Model):
    """Email-based invitation to join an institution under a specific role."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    email = models.EmailField()
    role = models.CharField(max_length=32, choices=MembershipRole.choices)
    status = models.CharField(
        max_length=24,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
    )
    token_hash = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sent_institution_invitations",
    )
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tenants_institution_invitation"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["institution", "email", "status"],
                name="idx_invitation_inst_email",
            ),
        ]

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @classmethod
    def issue(
        cls,
        *,
        institution: Institution,
        email: str,
        role: str,
        invited_by=None,
        ttl_hours: int = 72,
    ) -> tuple["InstitutionInvitation", str]:
        raw_token = secrets.token_urlsafe(32)
        normalized_email = email.strip().lower()
        invitation = cls.objects.create(
            institution=institution,
            email=normalized_email,
            role=role,
            status=InvitationStatus.PENDING,
            token_hash=cls.hash_token(raw_token),
            invited_by=invited_by,
            expires_at=timezone.now() + timedelta(hours=ttl_hours),
        )
        return invitation, raw_token

    @transaction.atomic
    def accept(self, user) -> InstitutionMembership:
        from .rls import db_tenant_context

        if not self.institution.is_active:
            raise ValidationError("Cannot accept invitation for an inactive institution.")
        if self.status != InvitationStatus.PENDING:
            raise ValidationError("Invitation is no longer pending.")
        if user.email.strip().lower() != self.email.strip().lower():
            raise ValidationError("Invitation email does not match authenticated user.")

        with db_tenant_context(self.institution_id, user_id=user.id, user_email=user.email):
            if timezone.now() > self.expires_at:
                self.status = InvitationStatus.EXPIRED
                self.save(update_fields=["status"])
                raise ValidationError("Invitation has expired.")

            membership, _created = InstitutionMembership.objects.update_or_create(
                institution=self.institution,
                user=user,
                defaults={
                    "role": self.role,
                    "status": MembershipStatus.ACTIVE,
                    "is_active": True,
                    "invited_by": self.invited_by,
                    "joined_at": timezone.now(),
                },
            )
            self.status = InvitationStatus.ACCEPTED
            self.accepted_at = timezone.now()
            self.save(update_fields=["status", "accepted_at"])
            return membership

    def __str__(self) -> str:
        return f"Invite({self.email} -> {self.institution.code} as {self.role})"


class TenantScopedQuerySet(models.QuerySet):
    """Reusable QuerySet base for future tenant-owned domain models."""

    def for_institution(self, institution: Institution | uuid.UUID):
        institution_id = (
            institution.id if isinstance(institution, Institution) else institution
        )
        return self.filter(institution_id=institution_id)

    def for_membership(
        self,
        membership: InstitutionMembership,
        *,
        owner_field: str = "user",
        recruiter_filter: dict | None = None,
    ):
        if not membership.is_effective:
            return self.none()

        base = self.for_institution(membership.institution_id)
        if membership.role in {
            MembershipRole.UNIVERSITY_ADMIN,
            MembershipRole.TP_OFFICER,
        }:
            return base
        if membership.role == MembershipRole.STUDENT:
            return base.filter(**{owner_field: membership.user})
        if membership.role == MembershipRole.RECRUITER:
            if recruiter_filter:
                return base.filter(**recruiter_filter)
            return base.none()
        return self.none()


class TenantScopedModel(models.Model):
    """Abstract base model enforcing mandatory institution foreign key scoping."""

    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_records",
    )

    objects = TenantScopedQuerySet.as_manager()

    class Meta:
        abstract = True


class SSOIdentityProvider(TenantScopedModel):
    """Tenant-scoped OIDC or SAML 2.0 Identity Provider configuration."""

    class Protocol(models.TextChoices):
        OIDC = "oidc", "OpenID Connect (OIDC)"
        SAML2 = "saml2", "SAML 2.0"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    protocol = models.CharField(max_length=16, choices=Protocol.choices, default=Protocol.OIDC)
    provider_name = models.CharField(max_length=120)
    issuer_url = models.URLField(blank=True)
    client_id = models.CharField(max_length=200, blank=True)
    client_secret_encrypted = models.TextField(blank=True)
    authorization_endpoint = models.URLField(blank=True)
    token_endpoint = models.URLField(blank=True)
    jwks_uri = models.URLField(blank=True)
    saml_entity_id = models.CharField(max_length=255, blank=True)
    saml_sso_url = models.URLField(blank=True)
    saml_x509_cert_pem = models.TextField(blank=True)
    allowed_email_domains = models.JSONField(default=list, blank=True)
    jit_provisioning_enabled = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_sso_provider"
        ordering = ["provider_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "id"],
                name="uniq_sso_provider_inst_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider_name} [{self.protocol}]"


class SSOStateNonce(TenantScopedModel):
    """Single-use state nonce ledger enforcing SSO CSRF and replay protection."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(
        SSOIdentityProvider,
        on_delete=models.CASCADE,
        related_name="state_nonces",
    )
    nonce_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tenants_sso_nonce"

