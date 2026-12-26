from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class CustomUserModelAndAuthTests(TestCase):
    """Tests for email-based User creation, password hashing, status, and auth API."""

    def setUp(self) -> None:
        self.client = APIClient()

    def test_create_user_normalizes_email_and_hashes_password(self) -> None:
        user = User.objects.create_user(
            email="  Student.One@Example.EDU ",
            password="StrongPass!2026",
            full_name="Student One",
            headline="Final Year CS",
        )
        self.assertEqual(user.email, "student.one@example.edu")
        self.assertTrue(user.username.startswith("student.one_"))
        self.assertNotEqual(user.password, "StrongPass!2026")
        self.assertTrue(user.check_password("StrongPass!2026"))
        self.assertTrue(user.is_active)
        self.assertEqual(user.get_display_name(), "Student One")

    def test_create_user_requires_email(self) -> None:
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="StrongPass!2026")

    def test_create_superuser_sets_admin_flags(self) -> None:
        admin = User.objects.create_superuser(
            email="admin@example.edu",
            password="AdminPass!2026",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)

    def test_email_login_and_profile_endpoints(self) -> None:
        User.objects.create_user(
            email="login.user@example.edu",
            password="ValidPassword!2026",
            full_name="Login User",
        )

        # Unauthenticated profile access is rejected
        unauth_res = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(unauth_res.status_code, status.HTTP_403_FORBIDDEN)

        # Valid email login succeeds
        login_res = self.client.post(
            "/api/v1/accounts/login/",
            {"email": "LOGIN.USER@example.edu", "password": "ValidPassword!2026"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertEqual(login_res.data["email"], "login.user@example.edu")

        # Profile GET and PATCH work for authenticated user
        me_res = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)

        patch_res = self.client.patch(
            "/api/v1/accounts/me/",
            {"headline": "Backend Engineer Candidate"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["headline"], "Backend Engineer Candidate")

    def test_inactive_user_cannot_login(self) -> None:
        User.objects.create_user(
            email="inactive@example.edu",
            password="ValidPassword!2026",
            is_active=False,
        )
        res = self.client.post(
            "/api/v1/accounts/login/",
            {"email": "inactive@example.edu", "password": "ValidPassword!2026"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
