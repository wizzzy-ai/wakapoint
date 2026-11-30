import re
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from dashboard.notifications import create_notification
from transport.models import Schedule

from .models import Booking, SeatReservation


CANCELLATION_CUTOFF_HOURS = 2
CANCELLATION_REFUND_PERCENT = Decimal('50')

_DURATION_PATTERN = re.compile(
    r'(?:(\d+)\s*(?:days?|d)\b)?\s*'
    r'(?:(\d+)\s*(?:hours?|hrs?|h)\b)?\s*'
    r'(?:(\d+)\s*(?:minutes?|mins?|m)\b)?',
    re.IGNORECASE,
)


def departure_datetime(schedule):
    departure = datetime.combine(schedule.departure_date, schedule.departure_time)
    return timezone.make_aware(departure, timezone.get_current_timezone())


def arrival_datetime(schedule):
    match = next(
        (
            candidate
            for candidate in _DURATION_PATTERN.finditer(
                schedule.route.duration_estimate or ''
            )
            if any(candidate.groups())
        ),
        None,
    )
    if match is None:
        return None
    days, hours, minutes = (int(value or 0) for value in match.groups())
    return departure_datetime(schedule) + timedelta(
        days=days,
        hours=hours,
        minutes=minutes,
    )


def occupied_seat_numbers(schedule):
    occupied = set(
        SeatReservation.objects.filter(
            schedule=schedule,
            booking__status='CONFIRMED',
        ).values_list('seat_number', flat=True)
    )
    bookings_without_reservations = (
        Booking.objects.filter(schedule=schedule, status='CONFIRMED')
        .prefetch_related('seat_reservations')
    )
    legacy_count = sum(
        max(0, booking.seats_booked - len(booking.seat_reservations.all()))
        for booking in bookings_without_reservations
    )
    for seat_number in range(1, schedule.bus.total_seats + 1):
        if legacy_count <= 0:
            break
        if seat_number not in occupied:
            occupied.add(seat_number)
            legacy_count -= 1
    return occupied


def cancel_booking_for_passenger(booking_id):
    with transaction.atomic():
        booking = Booking.objects.select_related('schedule').get(pk=booking_id)
        schedule = Schedule.objects.select_for_update().get(pk=booking.schedule_id)
        booking = Booking.objects.select_for_update().get(pk=booking_id)
        if booking.status != 'CONFIRMED':
            return None, 'Only confirmed bookings can be cancelled.'

        departure = departure_datetime(schedule)
        if timezone.now() >= departure:
            return None, 'The bus has departed. Missed trips are not refundable.'

        if timezone.now() >= departure - timedelta(hours=CANCELLATION_CUTOFF_HOURS):
            return None, (
                f'Cancellations close {CANCELLATION_CUTOFF_HOURS} hours before departure.'
            )

        if booking.payment_status == 'PAID':
            booking.refund_amount = (
                booking.total_amount * CANCELLATION_REFUND_PERCENT / Decimal('100')
            ).quantize(Decimal('0.01'))
            booking.payment_status = 'PARTIALLY_REFUNDED'
        else:
            booking.refund_amount = Decimal('0.00')
        booking.status = 'CANCELLED'
        booking.save(update_fields=['status', 'payment_status', 'refund_amount'])
        SeatReservation.objects.filter(booking=booking).delete()

    create_notification(
        booking.passenger,
        'Booking cancelled',
        f'Booking {booking.booking_ref} was cancelled. The recorded refund amount is '
        f'₦{booking.refund_amount:.2f}.',
        reverse('bookings:ticket_detail', args=[booking.booking_ref]),
    )
    return booking, None


def reschedule_booking(booking_id, destination_schedule_id):
    try:
        destination_schedule_id = int(destination_schedule_id)
    except (TypeError, ValueError):
        return None, 'Select a valid departure.'

    error = None
    updated_booking = None
    with transaction.atomic():
        booking = Booking.objects.select_related('schedule__route').get(pk=booking_id)
        source_schedule = Schedule.objects.select_for_update().get(pk=booking.schedule_id)
        booking = Booking.objects.select_for_update().get(pk=booking_id)
        if booking.status != 'CONFIRMED':
            error = 'Only confirmed bookings can be rescheduled.'
        elif timezone.now() >= departure_datetime(source_schedule) - timedelta(
            hours=CANCELLATION_CUTOFF_HOURS
        ):
            error = 'Rescheduling closes 2 hours before departure. Missed trips cannot be rescheduled.'
        else:
            destination_schedule = Schedule.objects.select_for_update().filter(
                pk=destination_schedule_id,
                route_id=source_schedule.route_id,
                status='SCHEDULED',
                fare=source_schedule.fare,
                route__is_active=True,
                bus__is_active=True,
            ).first()
            if destination_schedule is None:
                error = 'Choose an upcoming departure on the same route and fare.'
            elif departure_datetime(destination_schedule) <= timezone.now():
                error = 'Choose a future departure.'
            elif destination_schedule.available_seats < booking.seats_booked:
                error = 'The selected departure does not have enough seats.'
            else:
                occupied = occupied_seat_numbers(destination_schedule)
                new_seats = [
                    number for number in range(1, destination_schedule.bus.total_seats + 1)
                    if number not in occupied
                ][:booking.seats_booked]
                if len(new_seats) != booking.seats_booked:
                    error = 'The selected departure no longer has enough seats.'
                else:
                    SeatReservation.objects.filter(booking=booking).delete()
                    booking.schedule = destination_schedule
                    booking.refund_amount = Decimal('0.00')
                    booking.save(update_fields=['schedule', 'refund_amount'])
                    SeatReservation.objects.bulk_create([
                        SeatReservation(
                            booking=booking,
                            schedule=destination_schedule,
                            seat_number=seat_number,
                        )
                        for seat_number in new_seats
                    ])
                    passenger_details = list(
                        booking.passenger_details.order_by('pk')
                    )
                    for passenger, seat_number in zip(passenger_details, new_seats):
                        passenger.seat_number = seat_number
                    if passenger_details:
                        type(passenger_details[0]).objects.bulk_update(
                            passenger_details,
                            ['seat_number'],
                        )
                    updated_booking = booking

    if updated_booking:
        create_notification(
            updated_booking.passenger,
            'Booking rescheduled',
            f'Booking {updated_booking.booking_ref} was moved to a new departure. '
            'No refund was issued.',
            reverse('bookings:ticket_detail', args=[updated_booking.booking_ref]),
        )
    return updated_booking, error


def cancel_schedule_for_company(schedule_id):
    with transaction.atomic():
        schedule = Schedule.objects.select_for_update().get(pk=schedule_id)
        schedule.status = 'CANCELLED'
        schedule.save(update_fields=['status'])
        bookings = list(
            Booking.objects.select_for_update()
            .select_related('passenger')
            .filter(schedule=schedule, status='CONFIRMED')
        )
        for booking in bookings:
            if booking.payment_status in ('PAID', 'PARTIALLY_REFUNDED'):
                booking.refund_amount = booking.total_amount
                booking.payment_status = 'REFUNDED'
            else:
                booking.refund_amount = Decimal('0.00')
            booking.status = 'CANCELLED'
            booking.save(update_fields=['status', 'payment_status', 'refund_amount'])
        SeatReservation.objects.filter(booking__in=bookings).delete()
        for booking in bookings:
            create_notification(
                booking.passenger,
                'Departure cancelled by operator',
                f'The operator cancelled booking {booking.booking_ref}. The recorded '
                f'refund amount is ₦{booking.refund_amount:.2f}.',
                reverse('bookings:ticket_detail', args=[booking.booking_ref]),
            )
    return len(bookings)


def complete_arrived_trips(now=None):
    now = now or timezone.now()
    schedules = Schedule.objects.filter(
        status='SCHEDULED',
        departure_date__lte=timezone.localdate(now),
    ).select_related('route')
    completed_schedule_ids = []
    for schedule in schedules.iterator():
        arrival = arrival_datetime(schedule)
        if arrival and arrival <= now:
            completed_schedule_ids.append(schedule.pk)
    if not completed_schedule_ids:
        return 0

    with transaction.atomic():
        Schedule.objects.filter(
            pk__in=completed_schedule_ids,
            status='SCHEDULED',
        ).update(status='COMPLETED')
        return Booking.objects.filter(
            schedule_id__in=completed_schedule_ids,
            status='CONFIRMED',
        ).update(status='COMPLETED')
