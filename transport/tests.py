from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from transport.models import Schedule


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
