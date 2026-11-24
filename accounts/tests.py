from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from accounts.forms import PassengerRegistrationForm


class PassengerRegistrationTests(TestCase):
    def test_registration_assigns_passenger_role_and_hashes_password(self):
        form = PassengerRegistrationForm(
            data={
                "full_name": "Test Passenger",
                "email": "passenger@example.com",
                "phone": "0700000000",
                "password": "StrongPassword123",
                "password_confirm": "StrongPassword123",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()
        self.assertEqual(user.role, "PASSENGER")
        self.assertTrue(user.check_password("StrongPassword123"))
        self.assertFalse(user.password.startswith("StrongPassword123"))

    def test_password_must_be_at_least_eight_characters(self):
        form = PassengerRegistrationForm(
            data={
                "full_name": "Test Passenger",
                "email": "short@example.com",
                "phone": "0700000000",
                "password": "short",
                "password_confirm": "short",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("password", form.errors)
