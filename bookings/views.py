from datetime import datetime, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from transport.models import Schedule
from .forms import BookingCreateForm, TripSearchForm
from .models import Booking, PassengerDetail

CANCELLATION_CUTOFF_HOURS = 2


@login_required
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
                departure_date=travel_date,
                status='SCHEDULED',
            )
            .order_by('departure_time')
        )

    return render(request, 'bookings/search_trips.html', {
        'form': form,
        'schedules': schedules,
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

    if request.method == 'POST':
        form = BookingCreateForm(request.POST)
        if form.is_valid():
            seats_requested = form.cleaned_data['seats_booked']
            passenger_name = form.cleaned_data['passenger_name']
            passenger_phone = form.cleaned_data['passenger_phone']
            passenger_email = form.cleaned_data['passenger_email']

            try:
                with transaction.atomic():
                    locked_schedule = Schedule.objects.select_for_update().get(id=schedule.id)

                    if locked_schedule.status != 'SCHEDULED':
                        messages.error(request, "This schedule is no longer available for booking.")
                        return redirect('bookings:search_trips')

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

                messages.success(request, f"Booking confirmed! Reference: {booking.booking_ref}")
                return redirect('bookings:ticket_detail', booking_ref=booking.booking_ref)

            except Exception:
                messages.error(request, "An error occurred while processing your booking. Please try again.")
    else:
        form = BookingCreateForm(initial={
            'passenger_name': request.user.full_name,
            'passenger_phone': request.user.phone,
            'passenger_email': request.user.email,
        })

    return render(request, 'bookings/book_schedule.html', {
        'schedule': schedule,
        'form': form,
    })


@login_required
def booking_history(request):
    today = timezone.localdate()
    all_bookings = (
        Booking.objects.select_related('schedule__route', 'schedule__bus')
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
            Booking.objects.select_related('schedule__route', 'schedule__bus', 'passenger')
            .prefetch_related('passenger_details'),
            booking_ref=booking_ref,
        )
    else:
        booking = get_object_or_404(
            Booking.objects.select_related('schedule__route', 'schedule__bus', 'passenger')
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
        booking.status = 'CANCELLED'
        booking.save(update_fields=['status'])

    messages.success(request, f"Booking {booking.booking_ref} has been cancelled and seats released.")
    return redirect('bookings:booking_history')