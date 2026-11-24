from django.test import TestCase
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from accounts.permissions import admin_required
from django.core.exceptions import PermissionDenied


class AdminPermissionTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.passenger = get_user_model().objects.create_user(
            username="passenger",
            email="passenger@example.com",
            password="StrongPassword123",
            full_name="Test Passenger",
            phone="0700000000",
            role="PASSENGER",
        )

    def test_admin_required_denies_passenger(self):
        @admin_required
        def sample_view(request):
            return None

        request = self.factory.get("/dashboard/")
        request.user = self.passenger
        with self.assertRaises(PermissionDenied):
            sample_view(request)
