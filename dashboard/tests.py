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

from accounts.models import User
from bookings.models import Booking
from dashboard.models import Notification
from transport.models import Bus, Route, Schedule


class HomePageTests(TestCase):
    def test_homepage_serves_the_transport_design(self):
        Route.objects.create(
            origin='Kano',
            destination='Kaduna',
            duration_estimate='3 hours',
        )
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
        self.assertNotContains(response, 'THE JOURNEY, SIMPLIFIED')
        self.assertNotContains(response, 'react')
        self.assertContains(response, 'name="origin"')
        self.assertContains(response, 'Kano')
        self.assertContains(response, 'Kaduna')
        self.assertNotContains(response, 'Gusau')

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
        self.assertContains(response, '6:30 AM')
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
        self.assertContains(login_page, 'data-password-toggle')
        self.assertContains(login_page, 'accounts/password-visibility.js')
        self.assertContains(register_page, 'data-password-toggle', count=2)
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


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin@example.com',
            email='admin@example.com',
            password='SecurePass123!',
            full_name='Operations Admin',
            phone='08000000000',
            role='ADMIN',
        )
        self.passenger = User.objects.create_user(
            username='passenger@example.com',
            email='passenger@example.com',
            password='SecurePass123!',
            full_name='Test Passenger',
            phone='08000000001',
            role='PASSENGER',
        )
        self.route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours',
        )
        self.bus = Bus.objects.create(
            name_or_plate='ADMIN-REPORT-TEST',
            total_seats=36,
        )
        self.schedule = Schedule.objects.create(
            route=self.route,
            bus=self.bus,
            departure_date=timezone.localdate() + timedelta(days=1),
            departure_time='23:59',
            fare='25000.00',
        )

    def test_admin_dashboard_includes_required_operations_kpis(self):
        Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='25000.00',
            status='CONFIRMED',
            payment_status='PAID',
        )
        Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='10000.00',
            status='CONFIRMED',
            payment_status='PENDING',
        )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('dashboard:admin_overview'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['upcoming_departures'], 1)
        self.assertEqual(response.context['active_buses'], 1)
        self.assertEqual(response.context['confirmed_revenue'], 35000)
        self.assertTemplateUsed(response, 'dashboard/admin_overview.html')

    def test_admin_dashboard_links_to_custom_transport_management(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('dashboard:admin_overview'))

        self.assertContains(
            response,
            f'href="{reverse("transport:management_home")}"',
        )
        self.assertContains(response, 'Manage transport')

    def test_admin_booking_report_filters_by_booking_date(self):
        Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=3,
            total_amount='25000.00',
            status='CONFIRMED',
            payment_status='PAID',
        )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('dashboard:admin_booking_report'), {
            'start_date': timezone.localdate().isoformat(),
            'end_date': timezone.localdate().isoformat(),
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['booking_count'], 1)
        self.assertEqual(response.context['total_seats_booked'], 3)
        self.assertContains(response, 'ADMIN')

    def test_booking_notifications_are_private_and_can_be_marked_read(self):
        notification = Notification.objects.create(
            recipient=self.passenger,
            title='Booking confirmed',
            message='Your booking is ready.',
            target_url=reverse('bookings:my_ticket', args=['BSC-12345678']),
        )
        self.client.force_login(self.passenger)

        response = self.client.get(reverse('dashboard:notifications'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Booking confirmed')

        response = self.client.post(
            reverse('dashboard:mark_notification_read', args=[notification.pk])
        )
        self.assertRedirects(response, reverse('dashboard:notifications'))
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_admin_booking_report_without_filters_returns_all_bookings(self):
        Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='25000.00',
        )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('dashboard:admin_booking_report'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['booking_count'], 1)

    def test_admin_booking_report_paginates_without_dropping_filtered_bookings(self):
        for _ in range(51):
            Booking.objects.create(
                passenger=self.passenger,
                schedule=self.schedule,
                seats_booked=1,
                total_amount='25000.00',
            )
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('dashboard:admin_booking_report'),
            {'page': 2},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['booking_count'], 51)
        self.assertEqual(len(response.context['bookings']), 1)
        self.assertContains(response, 'Page 2 of 2')

    def test_admin_booking_report_rejects_reversed_date_range(self):
        self.client.force_login(self.admin)
        today = timezone.localdate()

        response = self.client.get(reverse('dashboard:admin_booking_report'), {
            'start_date': (today + timedelta(days=1)).isoformat(),
            'end_date': today.isoformat(),
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['booking_count'], 0)
        self.assertTrue(response.context['form'].has_error('end_date'))

    def test_staff_passenger_cannot_access_django_admin_models(self):
        staff_passenger = User.objects.create_user(
            username='staff-passenger@example.com',
            email='staff-passenger@example.com',
            password='SecurePass123!',
            full_name='Staff Passenger',
            phone='08000000002',
            role='PASSENGER',
            is_staff=True,
        )
        self.client.force_login(staff_passenger)

        response = self.client.get(reverse('admin:transport_route_changelist'))

        self.assertEqual(response.status_code, 403)
