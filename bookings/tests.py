from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking, PassengerDetail, SeatReservation
from bookings.services import (
    arrival_datetime,
    cancel_schedule_for_company,
    complete_arrived_trips,
)
from transport.models import Bus, Route, Schedule


class TripSearchPageTests(TestCase):
    def test_trip_search_is_rendered_by_django(self):
        Route.objects.create(
            origin='Kano',
            destination='Kaduna',
            duration_estimate='3 hours',
        )
        response = self.client.get(reverse('bookings:search_trips'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Find your journey.')
        self.assertContains(response, 'Kano')
        self.assertContains(response, 'Kaduna')
        self.assertNotContains(response, 'Gusau')
        self.assertContains(response, 'dashboard/nexora/js/site-light-rays.js')
        self.assertNotContains(response, 'dashboard/nexora/js/home-scene.js')


class TripSearchResultsTests(TestCase):
    def test_search_form_includes_custom_active_route_locations(self):
        Route.objects.create(
            origin='Ife',
            destination='Ogbomosho',
            duration_estimate='2 hours',
        )

        response = self.client.get(reverse('bookings:search_trips'))

        self.assertContains(response, 'Ife')
        self.assertContains(response, 'Ogbomosho')

    def test_search_choices_exclude_locations_without_active_routes(self):
        Route.objects.create(
            origin='Ife',
            destination='Ogbomosho',
            duration_estimate='2 hours',
        )
        Route.objects.create(
            origin='Kano',
            destination='Sokoto',
            duration_estimate='6 hours',
            is_active=False,
        )

        response = self.client.get(reverse('bookings:search_trips'))

        self.assertContains(response, 'Ife')
        self.assertContains(response, 'Ogbomosho')
        self.assertNotContains(response, 'Kano')
        self.assertNotContains(response, 'Sokoto')

    def test_search_form_rejects_a_route_pair_not_saved_as_an_active_route(self):
        Route.objects.create(
            origin='Ife',
            destination='Ogbomosho',
            duration_estimate='2 hours',
        )
        Route.objects.create(
            origin='Kano',
            destination='Enugu',
            duration_estimate='6 hours',
        )

        response = self.client.get(reverse('bookings:search_trips'), {
            'origin': 'Ife',
            'destination': 'Enugu',
        })

        self.assertContains(response, 'No active route is available')

    def test_search_results_show_demo_badge_and_route_image(self):
        route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours 30 mins',
        )
        bus = Bus.objects.create(
            name_or_plate='NEXORA-DEMO-SEARCH-TEST',
            bus_type='LUXURY',
            total_seats=36,
        )
        departure_date = timezone.localdate() + timedelta(days=1)
        Schedule.objects.create(
            route=route,
            bus=bus,
            departure_date=departure_date,
            departure_time='06:30',
            fare='28500.00',
        )

        response = self.client.get(reverse('bookings:search_trips'), {
            'origin': 'Lagos',
            'destination': 'Abuja',
            'travel_date': departure_date.isoformat(),
            'passengers': 1,
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'trip-cover')
        self.assertContains(response, 'National_Mosque_Abuja.jpg')
        self.assertContains(response, 'DEMO')


class BookingWorkflowTests(TestCase):
    def setUp(self):
        self.passenger = User.objects.create_user(
            username='traveller@example.com',
            email='traveller@example.com',
            password='SecurePass123!',
            full_name='Primary Traveller',
            phone='08000000000',
        )
        route = Route.objects.create(
            origin='Lagos',
            destination='Abuja',
            duration_estimate='11 hours',
        )
        bus = Bus.objects.create(
            name_or_plate='BOOKING-WORKFLOW-TEST',
            total_seats=4,
        )
        self.schedule = Schedule.objects.create(
            route=route,
            bus=bus,
            departure_date=timezone.localdate() + timedelta(days=2),
            departure_time='09:00',
            fare='12500.00',
        )
        self.client.force_login(self.passenger)

    def test_booking_saves_one_contact_record_and_seat_per_passenger(self):
        response = self.client.post(
            reverse('bookings:book_schedule', args=[self.schedule.pk]),
            {
                'seats_booked': '2',
                'seat_numbers': '1,2',
                'passengers-TOTAL_FORMS': '2',
                'passengers-INITIAL_FORMS': '2',
                'passengers-MIN_NUM_FORMS': '2',
                'passengers-MAX_NUM_FORMS': '2',
                'passengers-0-full_name': 'Primary Traveller',
                'passengers-0-phone': '08000000000',
                'passengers-0-email': 'traveller@example.com',
                'passengers-1-full_name': 'Second Traveller',
                'passengers-1-phone': '08000000002',
                'passengers-1-email': '',
            },
        )

        booking = Booking.objects.get(passenger=self.passenger)
        self.assertRedirects(
            response,
            reverse('bookings:my_ticket', args=[booking.booking_ref]),
            fetch_redirect_response=False,
        )
        self.assertEqual(booking.total_amount, 25000)
        self.assertEqual(booking.passenger_details.order_by('seat_number').first().seat_number, 1)
        self.assertEqual(booking.passenger_details.count(), 2)
        self.assertEqual(SeatReservation.objects.filter(booking=booking).count(), 2)
        self.assertEqual(self.schedule.available_seats, 2)
        self.assertEqual(
            set(booking.passenger_details.values_list('full_name', flat=True)),
            {'Primary Traveller', 'Second Traveller'},
        )

    def test_booking_form_renders_one_detail_form_per_requested_seat(self):
        response = self.client.get(
            reverse('bookings:book_schedule', args=[self.schedule.pk]),
            {'passengers': '2'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['passenger_formset'].forms), 2)
        self.assertContains(response, 'passengers-0-full_name')
        self.assertContains(response, 'passengers-1-full_name')

    def test_booking_page_loads_step_navigation_and_booking_script(self):
        response = self.client.get(
            reverse('bookings:book_schedule', args=[self.schedule.pk]),
            {'passengers': '1'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="passenger-details" hidden')
        self.assertContains(response, 'id="seat-continue"')
        self.assertContains(response, 'bookings/seat-booking.js')

    def test_cancellation_releases_reserved_seats_before_cutoff(self):
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='12500.00',
        )
        SeatReservation.objects.create(
            booking=booking,
            schedule=self.schedule,
            seat_number=1,
        )

        response = self.client.post(
            reverse('bookings:cancel_booking', args=[booking.booking_ref])
        )

        booking.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(booking.status, 'CANCELLED')
        self.assertEqual(booking.refund_amount, 6250)
        self.assertEqual(booking.payment_status, 'PARTIALLY_REFUNDED')
        self.assertFalse(booking.seat_reservations.exists())
        self.assertEqual(self.schedule.available_seats, 4)

    def test_reschedule_keeps_fare_and_reassigns_seats_without_refund(self):
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='12500.00',
        )
        SeatReservation.objects.create(
            booking=booking,
            schedule=self.schedule,
            seat_number=1,
        )
        PassengerDetail.objects.create(
            booking=booking,
            full_name='Primary Traveller',
            phone='08000000000',
            seat_number=1,
        )
        replacement = Schedule.objects.create(
            route=self.schedule.route,
            bus=self.schedule.bus,
            departure_date=timezone.localdate() + timedelta(days=5),
            departure_time='09:00',
            fare='12500.00',
        )

        response = self.client.post(
            reverse('bookings:reschedule_booking', args=[booking.booking_ref]),
            {'schedule_id': replacement.pk},
        )

        booking.refresh_from_db()
        self.assertRedirects(
            response,
            reverse('bookings:my_ticket', args=[booking.booking_ref]),
        )
        self.assertEqual(booking.schedule_id, replacement.pk)
        self.assertEqual(booking.refund_amount, 0)
        self.assertEqual(
            list(booking.seat_reservations.values_list('seat_number', flat=True)),
            [1],
        )
        self.assertEqual(
            booking.passenger_details.get().seat_number,
            1,
        )

    def test_missed_departure_cannot_be_cancelled_or_refunded(self):
        departure = timezone.localtime() - timedelta(days=1)
        missed_schedule = Schedule.objects.create(
            route=self.schedule.route,
            bus=self.schedule.bus,
            departure_date=departure.date(),
            departure_time=departure.time().replace(second=0, microsecond=0),
            fare='12500.00',
        )
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=missed_schedule,
            seats_booked=1,
            total_amount='12500.00',
        )

        response = self.client.post(
            reverse('bookings:cancel_booking', args=[booking.booking_ref])
        )

        booking.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(booking.status, 'CONFIRMED')
        self.assertEqual(booking.refund_amount, 0)

    def test_company_cancellation_records_full_refund(self):
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=1,
            total_amount='12500.00',
        )
        SeatReservation.objects.create(
            booking=booking,
            schedule=self.schedule,
            seat_number=1,
        )

        cancelled_count = cancel_schedule_for_company(self.schedule.pk)

        self.schedule.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(cancelled_count, 1)
        self.assertEqual(self.schedule.status, 'CANCELLED')
        self.assertEqual(booking.status, 'CANCELLED')
        self.assertEqual(booking.refund_amount, 12500)
        self.assertEqual(booking.payment_status, 'REFUNDED')
        self.assertFalse(booking.seat_reservations.exists())

    def test_arrived_trips_are_marked_complete(self):
        departure = timezone.localtime() - timedelta(hours=13)
        arrived_schedule = Schedule.objects.create(
            route=self.schedule.route,
            bus=self.schedule.bus,
            departure_date=departure.date(),
            departure_time=departure.time().replace(second=0, microsecond=0),
            fare='12500.00',
        )
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=arrived_schedule,
            seats_booked=1,
            total_amount='12500.00',
        )

        completed_count = complete_arrived_trips()

        arrived_schedule.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(completed_count, 1)
        self.assertEqual(arrived_schedule.status, 'COMPLETED')
        self.assertEqual(booking.status, 'COMPLETED')

    def test_booking_cannot_exceed_remaining_capacity(self):
        Booking.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            seats_booked=4,
            total_amount='50000.00',
        )

        response = self.client.post(
            reverse('bookings:book_schedule', args=[self.schedule.pk]),
            {
                'seats_booked': '1',
                'seat_numbers': '1',
                'passengers-TOTAL_FORMS': '1',
                'passengers-INITIAL_FORMS': '1',
                'passengers-MIN_NUM_FORMS': '1',
                'passengers-MAX_NUM_FORMS': '1',
                'passengers-0-full_name': 'Primary Traveller',
                'passengers-0-phone': '08000000000',
                'passengers-0-email': 'traveller@example.com',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(self.schedule.available_seats, 0)

    def test_cancellation_is_rejected_inside_two_hour_cutoff(self):
        departure = timezone.localtime() + timedelta(hours=1)
        schedule = Schedule.objects.create(
            route=self.schedule.route,
            bus=self.schedule.bus,
            departure_date=departure.date(),
            departure_time=departure.time().replace(second=0, microsecond=0),
            fare='12500.00',
        )
        booking = Booking.objects.create(
            passenger=self.passenger,
            schedule=schedule,
            seats_booked=1,
            total_amount='12500.00',
        )
        SeatReservation.objects.create(
            booking=booking,
            schedule=schedule,
            seat_number=1,
        )

        response = self.client.post(
            reverse('bookings:cancel_booking', args=[booking.booking_ref])
        )

        booking.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(booking.status, 'CONFIRMED')
        self.assertTrue(booking.seat_reservations.exists())
