import uuid
from django.conf import settings
from django.db import models
from transport.models import Schedule

class Booking(models.Model):
    STATUS_CHOICES = (
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
    )
    PAYMENT_CHOICES = (
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('PARTIALLY_REFUNDED', 'Partially refunded'),
        ('REFUNDED', 'Refunded'),
    )
    booking_ref = models.CharField(max_length=12, unique=True, editable=False)
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings'
    )
    schedule = models.ForeignKey(
        Schedule, on_delete=models.CASCADE, related_name='bookings'
    )
    seats_booked = models.PositiveIntegerField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='CONFIRMED')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='PAID')
    booked_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.booking_ref:
            self.booking_ref = f"BSC-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.booking_ref} - {self.passenger.full_name}"


class PassengerDetail(models.Model):
    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name='passenger_details'
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    seat_number = models.PositiveIntegerField(blank=True, null=True)

    def __str__(self):
        return f"{self.full_name} ({self.booking.booking_ref})"


class SeatReservation(models.Model):
    """Seat numbers reserved on a specific scheduled departure."""
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='seat_reservations')
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='seat_reservations')
    seat_number = models.PositiveIntegerField()

    class Meta:
        ordering = ['seat_number']
        constraints = [
            models.UniqueConstraint(fields=['schedule', 'seat_number'], name='unique_schedule_seat_reservation'),
            models.UniqueConstraint(fields=['booking', 'seat_number'], name='unique_booking_seat_reservation'),
        ]

    def __str__(self):
        return f"{self.schedule_id} · seat {self.seat_number}"


