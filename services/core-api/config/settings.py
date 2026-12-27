"""Django settings for TalentTrace Core API."""

import hashlib
import os
from pathlib import Path
import sys

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, True),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, ["http://localhost:3000"]),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    default="django-insecure-replace-in-local-env",
)

RLS_CONTEXT_SIGNING_KEY = env("TALENTTRACE_RLS_SIGNING_KEY", default="")
if not RLS_CONTEXT_SIGNING_KEY:
    # Isolated fallback preserves existing .env without exposing secrets;
    # production deployments should provision an independent TALENTTRACE_RLS_SIGNING_KEY.
    RLS_CONTEXT_SIGNING_KEY = hashlib.sha256(
        f"{SECRET_KEY}:talenttrace-rls-context-v1".encode("utf-8")
    ).hexdigest()

DJANGO_ENABLE_ADMIN = env.bool("DJANGO_ENABLE_ADMIN", default=False)

DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    # TalentTrace domain apps
    "accounts",
    "tenants",
    "students",
    "evidence",
    "competencies",
    "placements",
    "assessments",
    "audit",
    "ops",
    "integrations",
    "notifications",
    "badges",
    "billing",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "ops.middleware.CorrelationIdMiddleware",
    "ops.middleware.SecurityHeadersMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "tenants.middleware.TenantRlsContextMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# PostgreSQL 16 (local native installation) configured via environment variables.
def resolve_postgres_credentials(
    *,
    runtime_user: str,
    runtime_password: str,
    migration_user: str = "",
    migration_password: str = "",
    test_user: str = "",
    test_password: str = "",
    argv: list[str] | None = None,
) -> tuple[str, str, str]:
    """Selects separated PostgreSQL credentials for runtime, migrations, or test execution.

    Preserves single-credential local setups when optional POSTGRES_MIGRATION_* /
    POSTGRES_TEST_* variables are unset.
    """
    args = argv if argv is not None else sys.argv
    subcommand = args[1] if len(args) > 1 else ""
    migration_commands = {
        "migrate",
        "makemigrations",
        "squashmigrations",
        "sync_rls_signing_key",
    }

    if subcommand == "test" or os.environ.get("TALENTTRACE_USE_TEST_DB_ROLE") == "1":
        if test_user:
            pw = test_password if test_user != runtime_user else (test_password or runtime_password)
            return test_user, pw, "test"
        if migration_user:
            pw = migration_password if migration_user != runtime_user else (migration_password or runtime_password)
            return migration_user, pw, "migration_fallback"

    if (
        subcommand in migration_commands
        or os.environ.get("TALENTTRACE_USE_MIGRATION_DB_ROLE") == "1"
    ):
        if migration_user:
            pw = migration_password if migration_user != runtime_user else (migration_password or runtime_password)
            return migration_user, pw, "migration"

    return runtime_user, runtime_password, "runtime"


if env("DATABASE_URL", default=""):
    POSTGRES_CREDENTIAL_PROFILE = "url"
    DATABASES = {
        "default": env.db("DATABASE_URL"),
    }
    DATABASES["default"]["ATOMIC_REQUESTS"] = True
    DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
else:
    pg_options: dict[str, object] = {"connect_timeout": 5}
    pg_sslmode = env("POSTGRES_SSLMODE", default="")
    if pg_sslmode:
        pg_options["sslmode"] = pg_sslmode

    active_pg_user, active_pg_password, POSTGRES_CREDENTIAL_PROFILE = resolve_postgres_credentials(
        runtime_user=env("POSTGRES_USER", default="talenttrace"),
        runtime_password=env("POSTGRES_PASSWORD", default="replace-with-local-password"),
        migration_user=env("POSTGRES_MIGRATION_USER", default=""),
        migration_password=env("POSTGRES_MIGRATION_PASSWORD", default=""),
        test_user=env("POSTGRES_TEST_USER", default=""),
        test_password=env("POSTGRES_TEST_PASSWORD", default=""),
    )

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB", default="talenttrace_dev"),
            "USER": active_pg_user,
            "PASSWORD": active_pg_password,
            "HOST": env("POSTGRES_HOST", default="localhost"),
            "PORT": env("POSTGRES_PORT", default="5432"),
            "CONN_MAX_AGE": 60,
            "CONN_HEALTH_CHECKS": True,
            "ATOMIC_REQUESTS": True,
            "OPTIONS": pg_options,
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Session, CSRF, HTTPS, and browser security headers
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = env.int("SESSION_COOKIE_AGE", default=28800)  # 8 hours
SESSION_SAVE_EVERY_REQUEST = False
SESSION_COOKIE_SECURE = env.bool("DJANGO_SECURE_COOKIES", default=not DEBUG)

CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False  # SPA sends X-CSRFToken from csrftoken cookie
CSRF_COOKIE_SECURE = env.bool("DJANGO_SECURE_COOKIES", default=not DEBUG)

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=not DEBUG)
SECURE_HSTS_SECONDS = env.int(
    "DJANGO_SECURE_HSTS_SECONDS", default=0 if DEBUG else 31536000
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=["http://localhost:3000", "http://127.0.0.1:3000"],
)
AGENT_API_BASE_URL = env("AGENT_API_BASE_URL", default="http://127.0.0.1:8001")
ASSESSMENT_RUNNER_BASE_URL = env("ASSESSMENT_RUNNER_BASE_URL", default="http://127.0.0.1:8002")
ASSESSMENT_RUNNER_SIGNING_KEY = env("ASSESSMENT_RUNNER_SIGNING_KEY", default="")
if not ASSESSMENT_RUNNER_SIGNING_KEY:
    ASSESSMENT_RUNNER_SIGNING_KEY = hashlib.sha256(
        f"{SECRET_KEY}:talenttrace-runner-v1".encode("utf-8")
    ).hexdigest()

REDIS_URL = env("REDIS_URL", default="")
GITHUB_CLIENT_ID = env("GITHUB_CLIENT_ID", default="")
GITHUB_CLIENT_SECRET = env("GITHUB_CLIENT_SECRET", default="")
GITHUB_REDIRECT_URI = env(
    "GITHUB_REDIRECT_URI",
    default="http://localhost:3000/dashboard/student?github_callback=1",
)
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="noreply@talenttrace.local")

# Object storage & malware scanner (Phase 4B)
EVIDENCE_STORAGE_BACKEND = env("EVIDENCE_STORAGE_BACKEND", default="local")
EVIDENCE_S3_BUCKET = env("EVIDENCE_S3_BUCKET", default="")
EVIDENCE_S3_REGION = env("EVIDENCE_S3_REGION", default="us-east-1")
EVIDENCE_S3_ENDPOINT_URL = env("EVIDENCE_S3_ENDPOINT_URL", default="")
EVIDENCE_S3_ACCESS_KEY_ID = env("EVIDENCE_S3_ACCESS_KEY_ID", default="")
EVIDENCE_S3_SECRET_ACCESS_KEY = env("EVIDENCE_S3_SECRET_ACCESS_KEY", default="")
EVIDENCE_S3_KMS_KEY_ID = env("EVIDENCE_S3_KMS_KEY_ID", default="")
EVIDENCE_S3_PREFIX = env("EVIDENCE_S3_PREFIX", default="talenttrace/evidence")
EVIDENCE_GCS_BUCKET = env("EVIDENCE_GCS_BUCKET", default="")
EVIDENCE_GCS_CREDENTIALS_FILE = env("EVIDENCE_GCS_CREDENTIALS_FILE", default="")
CLAMAV_HOST = env("CLAMAV_HOST", default="")
CLAMAV_PORT = env.int("CLAMAV_PORT", default=3310)
EVIDENCE_REQUIRE_LIVE_AV = env.bool("EVIDENCE_REQUIRE_LIVE_AV", default=False)
TALENTTRACE_DISABLE_DEMO_LOGIN = env.bool("TALENTTRACE_DISABLE_DEMO_LOGIN", default=False)

# Enterprise identity, billing, push, and ERP boundaries (Phase 4C/4D)
TOTP_ISSUER = env("TOTP_ISSUER", default="TalentTrace")
WEBAUTHN_RP_ID = env("WEBAUTHN_RP_ID", default="localhost")
WEBAUTHN_RP_NAME = env("WEBAUTHN_RP_NAME", default="TalentTrace")
FCM_SERVER_KEY = env("FCM_SERVER_KEY", default="")
APNS_AUTH_KEY_PATH = env("APNS_AUTH_KEY_PATH", default="")
STRIPE_SECRET_KEY = env("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = env("STRIPE_WEBHOOK_SECRET", default="")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": env("DRF_THROTTLE_ANON", default="120/min"),
        "user": env("DRF_THROTTLE_USER", default="600/min"),
        "login": env("DRF_THROTTLE_LOGIN", default="15/min"),
        "mfa": env("DRF_THROTTLE_MFA", default="10/min"),
        "verify": env("DRF_THROTTLE_VERIFY", default="90/min"),
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "TalentTrace Core API",
    "DESCRIPTION": (
        "Authoritative system-of-record API for TalentTrace "
        "(tenants, accounts, students, evidence, competencies, placements, assessments, audit)."
    ),
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "MembershipStatusEnum": "tenants.models.MembershipStatus.choices",
        "AttemptStatusEnum": "assessments.models.AttemptStatus.choices",
        "DriveStatusEnum": "placements.models.DriveStatus.choices",
        "SkillProficiencyEnum": "competencies.models.SkillProficiency.choices",
    },
}
