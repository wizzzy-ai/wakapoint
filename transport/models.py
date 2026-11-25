from django.db import models
from django.db.models import Sum

class Route(models.Model):
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    duration_estimate = models.CharField(max_length=50, help_text="e.g., 4 hours 30 mins")
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('origin', 'destination')
        ordering = ['origin', 'destination']

    def __str__(self):
        return f"{self.origin} to {self.destination}"


class Bus(models.Model):
    BUS_TYPES = (
        ('STANDARD', 'Standard'),
        ('LUXURY', 'Luxury'),
        ('SLEEPER', 'Sleeper'),
    )
    name_or_plate = models.CharField(max_length=100, unique=True)
    bus_type = models.CharField(max_length=20, choices=BUS_TYPES, default='STANDARD')
    total_seats = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name_or_plate} ({self.bus_type} - {self.total_seats} seats)"


class Schedule(models.Model):
    STATUS_CHOICES = (
        ('SCHEDULED', 'Scheduled'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
    )
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='schedules')
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='schedules')
    departure_date = models.DateField()
    departure_time = models.TimeField()
    fare = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='SCHEDULED')

    class Meta:
        ordering = ['departure_date', 'departure_time']

    @property
    def available_seats(self):
        if hasattr(self, 'confirmed_seats_booked'):
            booked = self.confirmed_seats_booked
        else:
            booked = self.bookings.filter(status='CONFIRMED').aggregate(
                total=Sum('seats_booked')
            )['total'] or 0
        return max(0, self.bus.total_seats - booked)

    def __str__(self):
        return f"{self.route} | {self.departure_date} {self.departure_time}"