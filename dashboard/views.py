from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from accounts.permissions import admin_required
from accounts.models import User
from bookings.forms import TripSearchForm
from bookings.models import Booking
from bookings.services import arrival_datetime
from .forms import BookingReportFilterForm
from .models import Notification
from transport.destinations import FEATURED_DESTINATION_SPECS, destination_image_for
from transport.models import Bus, Route, Schedule


def home(request):
    presentation_by_route = {
        (item['origin'].casefold(), item['destination'].casefold()): item
        for item in FEATURED_DESTINATION_SPECS
    }
    featured_destinations = []
    active_routes = Route.objects.filter(is_active=True).order_by('origin', 'destination')
    for route in active_routes[:6]:
        presentation = presentation_by_route.get(
            (route.origin.casefold(), route.destination.casefold()),
            {},
        )
        image = destination_image_for(route.origin, route.destination)
        featured_destinations.append({
            **image,
            'eyebrow': presentation.get('eyebrow', 'AVAILABLE ROUTE'),
            'description': route.description or presentation.get(
                'description',
                'Browse upcoming scheduled trips for this route.',
            ),
            'route': route,
            'origin': route.origin,
            'destination': route.destination,
            'search_url': f"{reverse('bookings:search_trips')}?{urlencode({'origin': route.origin, 'destination': route.destination, 'passengers': 1})}",
        })

    today = timezone.localdate()
    current_time = timezone.localtime().time()
    departure_window = (
        Q(departure_date__gt=today)
        | Q(departure_date=today, departure_time__gte=current_time)
    )
    for destination in featured_destinations:
        route = destination['route']
        destination['next_schedule'] = (
            Schedule.objects.select_related('bus')
            .filter(
                route=route,
                status='SCHEDULED',
                route__is_active=True,
                bus__is_active=True,
            )
            .filter(departure_window)
            .order_by('departure_date', 'departure_time')
            .first()
            if route else None
        )
        if destination['next_schedule']:
            destination['next_schedule'].arrival_at = arrival_datetime(
                destination['next_schedule']
            )

    upcoming_schedules = list(
        Schedule.objects.select_related('route', 'bus')
        .filter(
            status='SCHEDULED',
            route__is_active=True,
            bus__is_active=True,
        )
        .filter(departure_window)
        .order_by('departure_date', 'departure_time')[:4]
    )
    for schedule in upcoming_schedules:
        schedule.arrival_at = arrival_datetime(schedule)
        schedule.destination_image = destination_image_for(
            schedule.route.origin, schedule.route.destination
        )
        schedule.is_demo = schedule.bus.name_or_plate.startswith('NEXORA-DEMO-')
        schedule.search_url = (
            f"{reverse('bookings:search_trips')}?"
            f"{urlencode({'origin': schedule.route.origin, 'destination': schedule.route.destination, 'travel_date': schedule.departure_date.isoformat(), 'passengers': 1})}"
        )

    return render(request, 'dashboard/home.html', {
        'body_route': 'home',
        'search_form': TripSearchForm(),
        'featured_destinations': featured_destinations,
        'upcoming_schedules': upcoming_schedules,
    })


@login_required
def overview(request):
    if request.user.is_admin_user():
        return redirect('dashboard:admin_overview')

    bookings = list(
        Booking.objects.select_related('schedule__route', 'schedule__bus').prefetch_related('seat_reservations')
        .filter(passenger=request.user)
        .order_by('-booked_at')
    )
    today = timezone.localdate()
    current_time = timezone.localtime().time()
    upcoming = [
        booking for booking in bookings
        if booking.status == 'CONFIRMED' and (
            booking.schedule.departure_date > today
            or (booking.schedule.departure_date == today and booking.schedule.departure_time >= current_time)
        )
    ]
    completed = [
        booking for booking in bookings
        if booking.status == 'COMPLETED'
        or (booking.status == 'CONFIRMED' and (
            booking.schedule.departure_date < today
            or (booking.schedule.departure_date == today and booking.schedule.departure_time < current_time)
        ))
    ]
    return render(request, 'dashboard/passenger_overview.html', {
        'bookings': bookings,
        'upcoming': sorted(
            upcoming,
            key=lambda booking: (
                booking.schedule.departure_date,
                booking.schedule.departure_time,
            ),
        ),
        'completed_count': len(completed),
        'cancelled_count': sum(booking.status == 'CANCELLED' for booking in bookings),
        'recent_bookings': bookings[:6],
        'active_page': 'overview',
        'is_dashboard': True,
        'body_route': 'app',
    })


@login_required
def admin_overview(request):
    if not request.user.is_admin_user():
        return redirect('dashboard:overview')

    today = timezone.localdate()
    now = timezone.localtime()
    upcoming_departures = Schedule.objects.filter(
        status='SCHEDULED', bus__is_active=True, route__is_active=True
    ).filter(
        Q(departure_date__gt=now.date())
        | Q(departure_date=now.date(), departure_time__gte=now.time())
    )
    revenue = Booking.objects.filter(
        status='CONFIRMED',
    ).aggregate(total=Sum('total_amount'))['total']
    return render(request, 'dashboard/admin_overview.html', {
        'today': today,
        'active_page': 'overview',
        'total_bookings': Booking.objects.count(),
        'upcoming_departures': upcoming_departures.count(),
        'active_buses': Bus.objects.filter(is_active=True).count(),
        'registered_passengers': User.objects.filter(role='PASSENGER').count(),
        'confirmed_revenue': revenue,
        'recent_bookings': Booking.objects.select_related(
            'passenger', 'schedule__route', 'schedule__bus'
        ).order_by('-booked_at')[:8],
        'upcoming_schedules': upcoming_departures.select_related(
            'route', 'bus'
        ).order_by('departure_date', 'departure_time')[:8],
    })


@login_required
def admin_booking_report(request):
    if not request.user.is_admin_user():
        return redirect('dashboard:overview')

    form = BookingReportFilterForm(request.GET or None)
    bookings = Booking.objects.select_related(
        'passenger', 'schedule__route', 'schedule__bus'
    ).order_by('-booked_at', '-pk')
    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        if start_date:
            bookings = bookings.filter(booked_at__date__gte=start_date)
        if end_date:
            bookings = bookings.filter(booked_at__date__lte=end_date)
    elif request.GET:
        bookings = bookings.none()
    booking_count = bookings.count()
    paid_revenue = bookings.filter(
        status='CONFIRMED',
        payment_status='PAID',
    ).aggregate(total=Sum('total_amount'))['total']
    total_seats_booked = bookings.aggregate(total=Sum('seats_booked'))['total'] or 0
    page_obj = Paginator(bookings, 50).get_page(request.GET.get('page'))
    return render(request, 'dashboard/admin_booking_report.html', {
        'form': form,
        'active_page': 'report',
        'bookings': page_obj.object_list,
        'page_obj': page_obj,
        'booking_count': booking_count,
        'total_seats_booked': total_seats_booked,
        'paid_revenue': paid_revenue,
        'is_dashboard': True,
        'body_route': 'admin',
    })


@login_required
def notifications(request):
    user_notifications = Notification.objects.filter(
        recipient=request.user,
    )
    return render(request, 'dashboard/notifications.html', {
        'notifications': user_notifications,
        'active_page': 'notifications',
        'body_route': 'app',
    })


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        recipient=request.user,
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    return redirect('dashboard:notifications')


@admin_required
def barcode_scanner(request):
    return render(request, 'dashboard/barcode_scanner.html', {
        'active_page': 'scanner',
        'body_route': 'admin',
    })


@admin_required
@require_POST
def ticket_lookup(request):
    booking_ref = request.POST.get('booking_ref', '').strip().upper()
    booking = get_object_or_404(Booking, booking_ref=booking_ref)
    return redirect('bookings:ticket_detail', booking_ref=booking.booking_ref)
