import re
from datetime import datetime, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from transport.destinations import destination_image_for
from transport.models import Schedule
from .forms import BookingCreateForm, TripSearchForm
from .models import Booking, PassengerDetail, SeatReservation

CANCELLATION_CUTOFF_HOURS = 2


def _occupied_seats(schedule):
    reservations = list(
        SeatReservation.objects.filter(schedule=schedule, booking__status='CONFIRMED')
        .values_list('seat_number', flat=True)
    )
    occupied = set(reservations)
    confirmed = Booking.objects.filter(schedule=schedule, status='CONFIRMED').prefetch_related('seat_reservations')
    legacy_count = sum(max(0, booking.seats_booked - len(booking.seat_reservations.all())) for booking in confirmed)
    for seat_no in range(1, schedule.bus.total_seats + 1):
        if legacy_count <= 0:
            break
        if seat_no not in occupied:
            occupied.add(seat_no)
            legacy_count -= 1
    return occupied


def _arrival_time(schedule):
    match = re.search(r'(\d+)\s*hours?(?:\s*(\d+)\s*(?:mins?|minutes?))?', schedule.route.duration_estimate or '', re.I)
    if not match:
        match = re.search(r'(\d+)\s*(?:h|hr)(?:\s*(\d+)\s*m)?', schedule.route.duration_estimate or '', re.I)
    if not match:
        return None
    departure = datetime.combine(schedule.departure_date, schedule.departure_time)
    return (departure + timedelta(hours=int(match.group(1)), minutes=int(match.group(2) or 0))).time()


def search_trips(request):
    form = TripSearchForm(request.GET or None)
    schedules = None

    if request.GET and form.is_valid():
        origin = form.cleaned_data['origin'].strip()
        destination = form.cleaned_data['destination'].strip()
        travel_date = form.cleaned_data['travel_date']

        schedules = (
            Schedule.objects.select_related('route', 'bus')
            .filter(
                route__origin__iexact=origin,
                route__destination__iexact=destination,
                route__is_active=True,
                bus__is_active=True,
                status='SCHEDULED',
            )
            .order_by('departure_time')
        )
        travel_date = travel_date or timezone.localdate()
        if travel_date == timezone.localdate():
            schedules = schedules.filter(
                Q(departure_date__gt=travel_date)
                | Q(departure_date=travel_date, departure_time__gte=timezone.localtime().time())
            )
        else:
            schedules = schedules.filter(departure_date__gte=travel_date)
        passenger_count = form.cleaned_data.get('passengers') or 1
        schedules = [s for s in schedules if s.available_seats >= passenger_count]
        for schedule in schedules:
            schedule.arrival_time = _arrival_time(schedule)
            schedule.destination_image = destination_image_for(
                schedule.route.origin, schedule.route.destination
            )
            schedule.is_demo = schedule.bus.name_or_plate.startswith('NEXORA-DEMO-')

    return render(request, 'bookings/search_trips.html', {
        'form': form,
        'schedules': schedules,
        'passengers': (form.cleaned_data.get('passengers') if form.is_bound and form.is_valid() else 1),
        'arrival_times': {s.id: _arrival_time(s) for s in schedules or []},
    })


@login_required
def book_schedule(request, schedule_id):
    schedule = get_object_or_404(
        Schedule.objects.select_related('route', 'bus'),
        id=schedule_id,
        status='SCHEDULED',
        route__is_active=True,
        bus__is_active=True,
    )

    passenger_count = 1
    if request.method == 'POST':
        try:
            passenger_count = max(1, min(6, int(request.POST.get('seats_booked', 1))))
        except (TypeError, ValueError):
            passenger_count = 1
    if request.method == 'POST':
        form = BookingCreateForm(request.POST)
        if form.is_valid():
            seats_requested = form.cleaned_data['seats_booked']
            try:
                selected_seats = [int(value) for value in form.cleaned_data['seat_numbers'].split(',') if value]
            except ValueError:
                selected_seats = []
            passenger_count = seats_requested
            if len(selected_seats) != seats_requested or len(set(selected_seats)) != seats_requested:
                form.add_error(None, 'Select a unique seat for each passenger.')
            elif any(n < 1 or n > schedule.bus.total_seats for n in selected_seats):
                form.add_error(None, 'One or more selected seats are invalid.')
            if form.errors:
                occupied_seats = _occupied_seats(schedule)
                return render(request, 'bookings/book_schedule.html', {
                    'schedule': schedule, 'form': form, 'passenger_count': passenger_count,
                    'occupied_seats': occupied_seats,
                    'seat_rows': [list(range(start, min(start + 4, schedule.bus.total_seats + 1))) for start in range(1, schedule.bus.total_seats + 1, 4)],
                })
            passenger_name = form.cleaned_data['passenger_name']
            passenger_phone = form.cleaned_data['passenger_phone']
            passenger_email = form.cleaned_data['passenger_email']

            try:
                with transaction.atomic():
                    locked_schedule = Schedule.objects.select_for_update().get(id=schedule.id)

                    if locked_schedule.status != 'SCHEDULED':
                        messages.error(request, "This schedule is no longer available for booking.")
                        return redirect('bookings:search_trips')

                    occupied_seats = _occupied_seats(locked_schedule)
                    if any(number in occupied_seats for number in selected_seats):
                        messages.error(request, 'A selected seat was just booked. Please choose available seats again.')
                        return redirect('bookings:book_schedule', schedule_id=schedule.id)
                    if seats_requested > locked_schedule.available_seats:
                        messages.error(
                            request,
                            f"Only {locked_schedule.available_seats} seat(s) remaining on this bus."
                        )
                        return redirect('bookings:book_schedule', schedule_id=schedule.id)

                    total_amount = locked_schedule.fare * seats_requested

                    booking = Booking.objects.create(
                        passenger=request.user,
                        schedule=locked_schedule,
                        seats_booked=seats_requested,
                        total_amount=total_amount,
                        status='CONFIRMED',
                        payment_status='PAID',
                    )

                    PassengerDetail.objects.create(
                        booking=booking,
                        full_name=passenger_name,
                        phone=passenger_phone,
                        email=passenger_email or request.user.email,
                    )
                    SeatReservation.objects.bulk_create([
                        SeatReservation(booking=booking, schedule=locked_schedule, seat_number=number)
                        for number in selected_seats
                    ])

                messages.success(request, f"Booking confirmed! Reference: {booking.booking_ref}")
                return redirect('bookings:ticket_detail', booking_ref=booking.booking_ref)

            except Exception:
                messages.error(request, "An error occurred while processing your booking. Please try again.")
    else:
        passenger_count = request.GET.get('passengers', '1')
        try:
            passenger_count = max(1, min(6, int(passenger_count)))
        except (TypeError, ValueError):
            passenger_count = 1
        form = BookingCreateForm(initial={
            'seats_booked': passenger_count,
            'passenger_name': request.user.full_name,
            'passenger_phone': request.user.phone,
            'passenger_email': request.user.email,
        })

    occupied_seats = _occupied_seats(schedule)
    return render(request, 'bookings/book_schedule.html', {
        'schedule': schedule,
        'form': form,
        'passenger_count': passenger_count,
        'occupied_seats': occupied_seats,
        'seat_rows': [list(range(start, min(start + 4, schedule.bus.total_seats + 1))) for start in range(1, schedule.bus.total_seats + 1, 4)],
    })


@login_required
def booking_history(request):
    today = timezone.localdate()
    all_bookings = (
        Booking.objects.select_related('schedule__route', 'schedule__bus').prefetch_related('seat_reservations')
        .filter(passenger=request.user)
        .order_by('-booked_at')
    )

    upcoming_bookings = [
        b for b in all_bookings
        if b.status == 'CONFIRMED' and b.schedule.departure_date >= today
    ]
    past_bookings = [
        b for b in all_bookings
        if b not in upcoming_bookings
    ]

    return render(request, 'bookings/booking_history.html', {
        'upcoming_bookings': upcoming_bookings,
        'past_bookings': past_bookings,
    })


@login_required
def ticket_detail(request, booking_ref):
    if request.user.is_admin_user():
        booking = get_object_or_404(
            Booking.objects.select_related('schedule__route', 'schedule__bus', 'passenger').prefetch_related('seat_reservations')
            .prefetch_related('passenger_details'),
            booking_ref=booking_ref,
        )
    else:
        booking = get_object_or_404(
            Booking.objects.select_related('schedule__route', 'schedule__bus', 'passenger').prefetch_related('seat_reservations')
            .prefetch_related('passenger_details'),
            booking_ref=booking_ref,
            passenger=request.user,
        )

    return render(request, 'bookings/ticket_detail.html', {'booking': booking})


@login_required
def cancel_booking(request, booking_ref):
    if request.method != 'POST':
        return redirect('bookings:booking_history')

    booking = get_object_or_404(
        Booking.objects.select_related('schedule'),
        booking_ref=booking_ref,
        passenger=request.user,
    )

    if booking.status != 'CONFIRMED':
        messages.warning(request, "Only confirmed bookings can be cancelled.")
        return redirect('bookings:ticket_detail', booking_ref=booking.booking_ref)

    departure_dt = timezone.make_aware(
        datetime.combine(booking.schedule.departure_date, booking.schedule.departure_time)
    )
    cutoff_dt = departure_dt - timedelta(hours=CANCELLATION_CUTOFF_HOURS)

    if timezone.now() >= cutoff_dt:
        messages.error(
            request,
            f"Cancellations are closed within {CANCELLATION_CUTOFF_HOURS} hours of departure."
        )
        return redirect('bookings:ticket_detail', booking_ref=booking.booking_ref)

    with transaction.atomic():
        SeatReservation.objects.filter(booking=booking).delete()
        booking.status = 'CANCELLED'
        booking.save(update_fields=['status'])

    messages.success(request, f"Booking {booking.booking_ref} has been cancelled and seats released.")
    return redirect('bookings:booking_history')
