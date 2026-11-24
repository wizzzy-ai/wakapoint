from datetime import time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from transport.models import Bus, Route, Schedule


DEMO_ROUTES = (
    ('Lagos', 'Abuja', '11 hours 30 mins'),
    ('Lagos', 'Port Harcourt', '8 hours 30 mins'),
    ('Abuja', 'Enugu', '6 hours 30 mins'),
)

DEMO_BUSES = (
    ('NEXORA-DEMO-01', 'LUXURY', 36),
    ('NEXORA-DEMO-02', 'STANDARD', 40),
    ('NEXORA-DEMO-03', 'SLEEPER', 30),
    ('NEXORA-DEMO-04', 'LUXURY', 36),
    ('NEXORA-DEMO-05', 'STANDARD', 40),
)

DEMO_SCHEDULES = (
    (0, 0, 1, '06:30', '28500.00'),
    (0, 1, 2, '19:30', '29250.00'),
    (0, 2, 3, '07:00', '28500.00'),
    (0, 3, 4, '18:45', '29250.00'),
    (1, 4, 1, '07:15', '24500.00'),
    (1, 0, 2, '19:00', '25000.00'),
    (1, 1, 3, '06:45', '24500.00'),
    (2, 2, 1, '08:00', '22000.00'),
    (2, 3, 2, '19:15', '22500.00'),
    (2, 4, 4, '06:30', '22000.00'),
)


class Command(BaseCommand):
    help = 'Create ten fictional demo schedules for preview and booking-flow testing.'

    @transaction.atomic
    def handle(self, *args, **options):
        routes = []
        for origin, destination, duration in DEMO_ROUTES:
            route, _ = Route.objects.get_or_create(
                origin=origin,
                destination=destination,
                defaults={
                    'duration_estimate': duration,
                    'description': 'Fictional demo route; not an actual transport service.',
                },
            )
            if not route.is_active:
                raise CommandError(f'The demo route {route} is inactive.')
            routes.append(route)

        buses = []
        for name, bus_type, total_seats in DEMO_BUSES:
            bus, _ = Bus.objects.get_or_create(
                name_or_plate=name,
                defaults={
                    'bus_type': bus_type,
                    'total_seats': total_seats,
                    'is_active': True,
                },
            )
            if not bus.is_active:
                raise CommandError(f'The demo bus {name} is inactive.')
            buses.append(bus)

        today = timezone.localdate()
        created_count = 0
        existing_count = 0
        for route_index, bus_index, day_offset, departure, fare in DEMO_SCHEDULES:
            schedule, created = Schedule.objects.get_or_create(
                route=routes[route_index],
                bus=buses[bus_index],
                departure_date=today + timedelta(days=day_offset),
                departure_time=time.fromisoformat(departure),
                defaults={
                    'fare': Decimal(fare),
                    'status': 'SCHEDULED',
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Created {created_count} demo trip(s); {existing_count} already existed. '
            'These schedules are fictional and for preview only.'
        ))
