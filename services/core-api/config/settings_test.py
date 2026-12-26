"""Explicit test-only settings using SQLite when PostgreSQL is unavailable."""

import os

from .settings import *  # noqa: F401, F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("TEST_SQLITE_PATH", str(BASE_DIR / "test_db.sqlite3")),  # noqa: F405
        "ATOMIC_REQUESTS": True,
    }
}

# Keep local HTTP test client traffic unblocked while permitting explicit HTTPS tests.
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "talenttrace-test-cache",
    }
}
