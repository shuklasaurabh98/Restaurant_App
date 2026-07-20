"""Tests for the accounts app."""

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import Address
from apps.accounts.services import UserRegistrationService

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_with_email(self):
        user = User.objects.create_user(
            email="guest@example.com",
            password="SecurePass123!",
            first_name="Ada",
        )
        self.assertEqual(user.email, "guest@example.com")
        self.assertTrue(user.check_password("SecurePass123!"))
        self.assertFalse(user.is_staff)
        self.assertEqual(user.display_name, "Ada")

    def test_email_must_be_unique(self):
        User.objects.create_user(email="dup@example.com", password="SecurePass123!")
        with self.assertRaises(Exception):
            User.objects.create_user(email="dup@example.com", password="OtherPass123!")

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="AdminPass123!",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.email_verified)

    def test_address_default_uniqueness(self):
        user = User.objects.create_user(email="addr@example.com", password="SecurePass123!")
        a1 = Address.objects.create(
            user=user,
            full_name="Ada Lovelace",
            phone="9999999999",
            line1="1 Park Ave",
            city="Mumbai",
            state="MH",
            postal_code="400001",
            is_default=True,
        )
        a2 = Address.objects.create(
            user=user,
            full_name="Ada Lovelace",
            phone="9999999999",
            line1="2 Park Ave",
            city="Mumbai",
            state="MH",
            postal_code="400002",
            is_default=True,
        )
        a1.refresh_from_db()
        self.assertFalse(a1.is_default)
        self.assertTrue(a2.is_default)


class RegistrationServiceTests(TestCase):
    def test_register_normalizes_email(self):
        user = UserRegistrationService.register(
            email="  MixedCase@Example.COM ",
            password="SecurePass123!",
            first_name="Grace",
        )
        self.assertEqual(user.email, "mixedcase@example.com")


class AuthViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.password = "SecurePass123!"
        self.user = User.objects.create_user(
            email="diner@example.com",
            password=self.password,
            first_name="Dinah",
        )

    def test_register_page_loads(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertEqual(response.status_code, 200)

    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "email": "newguest@example.com",
                "first_name": "New",
                "last_name": "Guest",
                "phone": "",
                "password1": "SecurePass123!",
                "password2": "SecurePass123!",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="newguest@example.com").exists())
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_success(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "diner@example.com",
                "password": self.password,
                "remember_me": True,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)

    def test_profile_authenticated(self):
        self.client.login(email="diner@example.com", password=self.password)
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "diner@example.com")
