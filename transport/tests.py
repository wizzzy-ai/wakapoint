from datetime import time, timedelta
from io import StringIO

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking, SeatReservation
from transport.admin import ScheduleAdmin
from transport.forms import BusForm
from transport.models import Bus, Route, Schedule


class SeedDemoTripsCommandTests(TestCase):
    def test_seed_command_creates_ten_schedules_and_is_idempotent(self):
        output = StringIO()
        call_command('seed_demo_trips', stdout=output)

        self.assertIn('Created 10 demo trip(s); 0 already existed.', output.getvalue())
        self.assertEqual(
            Schedule.objects.filter(
                bus__name_or_plate__startswith='NEXORA-DEMO-'
            ).count(),
            10,
        )
        output = StringIO()
        call_command('seed_demo_trips', stdout=output)

        self.assertIn('Created 0 demo trip(s); 10 already existed.', output.getvalue())
        self.assertEqual(
            Schedule.objects.filter(
                bus__name_or_plate__startswith='NEXORA-DEMO-'
            ).count(),
            10,
        )


class ScheduleAdminPermissionTests(TestCase):
    def test_departed_schedules_cannot_be_changed_or_deleted(self):
        user_model = get_user_model()
        admin_user = user_model.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='SecurePass123!',
            full_name='Operations Admin',
            phone='08000000000',
            role='ADMIN',
        )
        route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours',
        )
        bus = Bus.objects.create(name_or_plate='ADMIN-GUARD-TEST', total_seats=36)
        past_schedule = Schedule.objects.create(
            route=route,
            bus=bus,
            departure_date=timezone.localdate() - timedelta(days=1),
            departure_time=time(9, 0),
            fare='25000.00',
        )
        request = RequestFactory().get('/admin/transport/schedule/')
        request.user = admin_user
        model_admin = ScheduleAdmin(Schedule, AdminSite())

        self.assertFalse(model_admin.has_change_permission(request, past_schedule))
        self.assertFalse(model_admin.has_delete_permission(request, past_schedule))
        self.assertNotIn('delete_selected', model_admin.get_actions(request))

        upcoming_schedule = Schedule.objects.create(
            route=route,
            bus=bus,
            departure_date=timezone.localdate() + timedelta(days=2),
            departure_time=time(9, 0),
            fare='25000.00',
        )
        Booking.objects.create(
            passenger=admin_user,
            schedule=upcoming_schedule,
            seats_booked=1,
            total_amount='25000.00',
        )
        upcoming_schedule = model_admin.get_queryset(request).get(
            pk=upcoming_schedule.pk
        )
        self.assertFalse(
            model_admin.has_change_permission(request, upcoming_schedule)
        )
        self.assertFalse(
            model_admin.has_delete_permission(request, upcoming_schedule)
        )

        self.client.force_login(admin_user)
        for url_name in (
            'admin:transport_route_add',
            'admin:transport_bus_add',
            'admin:transport_schedule_add',
        ):
            with self.subTest(admin_form=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

class TransportManagementViewTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(
            username='fleet-admin@example.com',
            email='fleet-admin@example.com',
            password='SecurePass123!',
            full_name='Fleet Admin',
            phone='08000000000',
            role='ADMIN',
        )
        self.passenger = user_model.objects.create_user(
            username='fleet-passenger@example.com',
            email='fleet-passenger@example.com',
            password='SecurePass123!',
            full_name='Test Passenger',
            phone='08000000001',
        )
        self.route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours',
        )
        self.bus = Bus.objects.create(
            name_or_plate='FLEET-MANAGEMENT-TEST',
            total_seats=4,
        )
        self.schedule = Schedule.objects.create(
            route=self.route,
            bus=self.bus,
            departure_date=timezone.localdate() + timedelta(days=2),
            departure_time=time(9, 0),
            fare='25000.00',
        )

    def test_management_pages_require_admin_role(self):
        url = reverse('transport:route_list')
        response = self.client.get(url)
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={url}",
            fetch_redirect_response=False,
        )

        self.client.force_login(self.passenger)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_management_home_and_list_screens_render(self):
        self.client.force_login(self.admin)

        for name in (
            'transport:management_home',
            'transport:route_list',
            'transport:bus_list',
            'transport:schedule_list',
            'transport:route_create',
            'transport:bus_create',
            'transport:schedule_create',
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Transport management')

    def test_admin_can_create_and_filter_routes_and_buses(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('transport:route_create'), {
            'origin': 'Kano',
            'destination': 'Kaduna',
            'duration_estimate': '3 hours',
            'description': 'Northern express',
            'is_active': 'on',
        })
        self.assertRedirects(response, reverse('transport:route_list'))
        self.assertTrue(Route.objects.filter(origin='Kano', destination='Kaduna').exists())

        duplicate = self.client.post(reverse('transport:route_create'), {
            'origin': 'lagos',
            'destination': 'ABUJA',
            'duration_estimate': '12 hours',
        })
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(
            Route.objects.filter(
                origin__iexact='Lagos',
                destination__iexact='Abuja',
            ).count(),
            1,
        )
        self.assertTrue(Route.objects.filter(origin='Kano', destination='Kaduna').exists())
        route = Route.objects.get(origin='Kano', destination='Kaduna')
        self.client.post(reverse('transport:route_toggle_active', args=[route.pk]))
        route.refresh_from_db()
        self.assertFalse(route.is_active)

        self.client.post(
            reverse('transport:bus_toggle_active', args=[self.bus.pk])
        )
        self.bus.refresh_from_db()
        self.assertFalse(self.bus.is_active)
        response = self.client.get(reverse('transport:bus_list'), {'status': 'inactive'})
        self.assertContains(response, self.bus.name_or_plate)

    def test_admin_can_edit_routes_buses_and_create_schedules(self):
        self.client.force_login(self.admin)
        route_response = self.client.post(
            reverse('transport:route_update', args=[self.route.pk]),
            {
                'origin': 'Lagos',
                'destination': 'Abuja',
                'duration_estimate': '10 hours',
                'description': 'Updated route',
                'is_active': 'on',
            },
        )
        self.assertRedirects(route_response, reverse('transport:route_list'))
        self.route.refresh_from_db()
        self.assertEqual(self.route.duration_estimate, '10 hours')

        bus_response = self.client.post(
            reverse('transport:bus_update', args=[self.bus.pk]),
            {
                'name_or_plate': self.bus.name_or_plate,
                'bus_type': 'LUXURY',
                'total_seats': 6,
                'is_active': 'on',
            },
        )
        self.assertRedirects(bus_response, reverse('transport:bus_list'))
        self.bus.refresh_from_db()
        self.assertEqual(self.bus.total_seats, 6)

        departure_date = timezone.localdate() + timedelta(days=4)
        schedule_response = self.client.post(
            reverse('transport:schedule_create'),
            {
                'route': self.route.pk,
                'bus': self.bus.pk,
                'departure_date': departure_date.isoformat(),
                'departure_time': '11:00',
                'fare': '30000.00',
            },
        )
        self.assertRedirects(schedule_response, reverse('transport:schedule_list'))
        schedule = Schedule.objects.get(departure_date=departure_date)
        self.assertEqual(schedule.bus.total_seats, 6)

    def test_bus_capacity_cannot_drop_below_confirmed_seats(self):
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=3,
            total_amount='75000.00',
        )
        form = BusForm(
            {
                'name_or_plate': self.bus.name_or_plate,
                'bus_type': self.bus.bus_type,
                'total_seats': 2,
                'is_active': 'on',
            },
            instance=self.bus,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('total_seats', form.errors)
        self.assertEqual(booking.status, 'CONFIRMED')

    def test_schedule_filters_and_cancellation_update_bookings(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('transport:schedule_list'), {
            'departure_date': self.schedule.departure_date.isoformat(),
            'route': self.route.pk,
            'status': 'SCHEDULED',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['schedules']), [self.schedule])

        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='25000.00',
        )
        SeatReservation.objects.create(
            booking=booking,
            schedule=self.schedule,
            seat_number=1,
        )
        edit_response = self.client.get(
            reverse('transport:schedule_update', args=[self.schedule.pk])
        )
        self.assertRedirects(edit_response, reverse('transport:schedule_list'))
        response = self.client.post(
            reverse('transport:schedule_cancel', args=[self.schedule.pk])
        )

        self.assertRedirects(response, reverse('transport:schedule_list'))
        self.schedule.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(self.schedule.status, 'CANCELLED')
        self.assertEqual(booking.status, 'CANCELLED')
        self.assertEqual(self.schedule.available_seats, self.bus.total_seats)

    def test_departed_schedule_can_be_completed_but_not_edited(self):
        past = timezone.localtime() - timedelta(hours=3)
        departed_schedule = Schedule.objects.create(
            route=self.route,
            bus=self.bus,
            departure_date=past.date(),
            departure_time=past.time().replace(second=0, microsecond=0),
            fare='25000.00',
        )
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=departed_schedule,
            seats_booked=1,
            total_amount='25000.00',
        )
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('transport:schedule_update', args=[departed_schedule.pk])
        )
        self.assertRedirects(response, reverse('transport:schedule_list'))

        response = self.client.post(
            reverse('transport:schedule_complete', args=[departed_schedule.pk])
        )
        self.assertRedirects(response, reverse('transport:schedule_list'))
        departed_schedule.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(departed_schedule.status, 'COMPLETED')
        self.assertEqual(booking.status, 'COMPLETED')
