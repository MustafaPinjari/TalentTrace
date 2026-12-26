import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager for email-authenticated TalentTrace users."""

    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email: str) -> str:
        if not email:
            return ""
        return super().normalize_email(email).strip().lower()

    def _build_default_username(self, email: str) -> str:
        local_part = email.split("@", 1)[0][:100] or "user"
        return f"{local_part}_{uuid.uuid4().hex[:8]}"

    def create_user(
        self,
        email: str,
        password: str | None = None,
        **extra_fields,
    ):
        if not email:
            raise ValueError("Users must have an email address.")

        normalized_email = self.normalize_email(email)
        username = extra_fields.pop("username", None) or self._build_default_username(
            normalized_email
        )

        user = self.model(
            email=normalized_email,
            username=username,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.full_clean(exclude=["password"])
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        **extra_fields,
    ):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.INSTITUTION_ADMIN)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        if not password:
            raise ValueError("Superuser must have a password.")

        return self.create_user(email=email, password=password, **extra_fields)


class User(AbstractUser):
    """Custom user model supporting email-based authentication and profile metadata."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        PLACEMENT_OFFICER = "placement_officer", "Placement Officer"
        RECRUITER = "recruiter", "Recruiter"
        INSTITUTION_ADMIN = "institution_admin", "Institution Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)
    headline = models.CharField(max_length=255, blank=True)
    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text=(
            "Default account role hint; authoritative per-institution roles live on "
            "tenants.InstitutionMembership."
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "accounts_user"
        ordering = ["-date_joined"]

    def clean(self) -> None:
        super().clean()
        if self.email:
            self.email = UserManager.normalize_email(self.email)

    def get_display_name(self) -> str:
        if self.full_name.strip():
            return self.full_name.strip()
        full = f"{self.first_name} {self.last_name}".strip()
        return full or self.email

    def __str__(self) -> str:
        return self.email
