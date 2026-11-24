from datetime import timedelta

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from transport.models import Bus, Route, Schedule


class TripSearchPageTests(SimpleTestCase):
    def test_trip_search_is_rendered_by_django(self):
        response = self.client.get(reverse('bookings:search_trips'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Find your journey.')
        self.assertContains(response, 'Abia — Umuahia')
        self.assertContains(response, 'Federal Capital Territory — Abuja')
        self.assertContains(response, 'Zamfara — Gusau')
        self.assertContains(response, 'dashboard/nexora/js/site-light-rays.js')
        self.assertNotContains(response, 'dashboard/nexora/js/home-scene.js')


class TripSearchResultsTests(TestCase):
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
