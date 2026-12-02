import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model configured prior to initial database migrations."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        PLACEMENT_OFFICER = "placement_officer", "Placement Officer"
        RECRUITER = "recruiter", "Recruiter"
        INSTITUTION_ADMIN = "institution_admin", "Institution Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "accounts_user"
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"
