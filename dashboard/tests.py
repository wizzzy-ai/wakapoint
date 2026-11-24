from datetime import timedelta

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
from django.urls import reverse
from django.utils import timezone

from transport.models import Bus, Route, Schedule


class HomePageTests(TestCase):
    def test_homepage_serves_the_transport_design(self):
        response = self.client.get(reverse('dashboard:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your Journey.')
        self.assertContains(response, 'dashboard/nexora/styles.css')
        self.assertContains(response, 'dashboard/nexora/site.js')
        self.assertContains(response, 'id="scene-canvas"')
        self.assertContains(response, 'id="scene-fallback"')
        self.assertContains(response, 'class="light-rays site-light-rays"')
        self.assertContains(response, 'type="module"')
        self.assertContains(response, 'dashboard/nexora/js/home-scene.js')
        self.assertContains(response, 'id="hero-globe"')
        self.assertContains(response, 'dashboard/nexora/js/globe-study-04.js')
        self.assertNotContains(response, 'THE JOURNEY, SIMPLIFIED')
        self.assertNotContains(response, 'react')
        self.assertContains(response, 'name="origin"')
        self.assertContains(response, 'Abia — Umuahia')
        self.assertContains(response, 'Federal Capital Territory — Abuja')
        self.assertContains(response, 'Zamfara — Gusau')

    def test_homepage_shows_upcoming_demo_trips_with_destination_images(self):
        route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours 30 mins',
        )
        bus = Bus.objects.create(
            name_or_plate='NEXORA-DEMO-TEST',
            bus_type='LUXURY',
            total_seats=36,
        )
        Schedule.objects.create(
            route=route,
            bus=bus,
            departure_date=timezone.localdate() + timedelta(days=1),
            departure_time='06:30',
            fare='28500.00',
        )

        response = self.client.get(reverse('dashboard:home'))

        self.assertContains(response, 'Lagos')
        self.assertContains(response, 'Abuja')
        self.assertContains(response, 'home-trip-cover')
        self.assertContains(response, 'National_Mosque_Abuja.jpg')
        self.assertContains(response, 'home-trip-demo">DEMO')
        self.assertContains(response, 'data-flip-card')
        self.assertContains(response, 'data-flip-toggle')
        self.assertContains(response, 'dashboard/nexora/js/tilted-card.js?v=20261123-flip3')
        self.assertContains(response, 'destination-next-time')
        self.assertContains(response, '06:30')
        self.assertContains(response, 'destination-next-coach')
        self.assertContains(response, 'Luxury')

    def test_account_screens_use_django_templates(self):
        login_page = self.client.get(reverse('accounts:login'))
        register_page = self.client.get(reverse('accounts:register'))

        self.assertEqual(login_page.status_code, 200)
        self.assertEqual(register_page.status_code, 200)
        self.assertContains(login_page, 'wakapoint-journey-logo.png')
        self.assertContains(register_page, 'wakapoint-journey-logo.png')
        self.assertContains(login_page, 'name="password"')
        self.assertContains(register_page, 'name="password1"')
        self.assertContains(login_page, 'class="light-rays auth-light-rays"')
        self.assertContains(register_page, 'class="light-rays auth-light-rays"')
        self.assertContains(login_page, 'dashboard/nexora/js/site-light-rays.js')
        self.assertNotContains(login_page, 'home-scene.js')

    def test_booking_search_uses_sitewide_light_rays(self):
        response = self.client.get(reverse('bookings:search_trips'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="light-rays site-light-rays"')
        self.assertContains(response, 'dashboard/nexora/js/site-light-rays.js')

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard:overview'))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('dashboard:overview')}",
            fetch_redirect_response=False,
        )
