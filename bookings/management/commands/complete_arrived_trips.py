from django.core.management.base import BaseCommand

from bookings.services import complete_arrived_trips


class Command(BaseCommand):
    help = 'Mark trips and bookings complete after their estimated arrival time.'

    def handle(self, *args, **options):
        completed_bookings = complete_arrived_trips()
        self.stdout.write(
            self.style.SUCCESS(
                f'Marked {completed_bookings} arrived booking(s) as completed.'
            )
        )
