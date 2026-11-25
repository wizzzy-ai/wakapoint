from datetime import date
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.permissions import admin_required
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from transport.models import Bus, Route, Schedule


def apply_booking_filters(queryset, request):
    date_filter = request.GET.get("date")
    route_id = request.GET.get("route")
    status_filter = request.GET.get("status")
    passenger = request.GET.get("passenger")

    if date_filter:
        try:
            selected_date = date.fromisoformat(date_filter)
            queryset = queryset.filter(booked_at__date=selected_date)
        except ValueError:
            pass
    if route_id:
        queryset = queryset.filter(schedule__route_id=route_id)
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    if passenger:
        queryset = queryset.filter(
            Q(passenger__full_name__icontains=passenger)
            | Q(passenger__email__icontains=passenger)
        )
    return queryset


@admin_required
def dashboard_home(request):
    today = timezone.localdate()
    booking_queryset = Booking.objects.all()
    confirmed_revenue = (
        booking_queryset.filter(status="CONFIRMED").aggregate(
            total=Sum("total_amount")
        )["total"]
        or Decimal("0.00")
    )

    context = {
        "total_bookings": booking_queryset.count(),
        "todays_departures": Schedule.objects.filter(
            departure_date=today
        ).exclude(status="CANCELLED").count(),
        "confirmed_revenue": confirmed_revenue,
        "active_routes": Route.objects.filter(is_active=True).count(),
        "active_buses": Bus.objects.filter(is_active=True).count(),
    }
    return render(request, "dashboard/dashboard.html", context)


@admin_required
def booking_list(request):
    bookings = (
        Booking.objects.select_related(
            "passenger",
            "schedule",
            "schedule__route",
            "schedule__bus",
        )
        .prefetch_related("passenger_details")
    )
    bookings = apply_booking_filters(bookings, request)

    context = {
        "bookings": bookings,
        "routes": Route.objects.filter(is_active=True).order_by(
            "origin", "destination"
        ),
        "status_choices": Booking.STATUS_CHOICES,
        "payment_choices": Booking.PAYMENT_CHOICES,
        "filters": request.GET,
    }
    return render(request, "dashboard/bookings.html", context)


@admin_required
@require_POST
def toggle_payment_status(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    payment_status = request.POST.get("payment_status")
    if payment_status not in dict(Booking.PAYMENT_CHOICES):
        return render(
            request,
            "dashboard/payment_toggle_error.html",
            {"error": "Invalid payment status."},
            status=400,
        )

    booking.payment_status = payment_status
    booking.save(update_fields=["payment_status"])

    next_url = request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("dashboard:bookings")


@admin_required
def booking_report(request):
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    report_bookings = (
        Booking.objects.select_related(
            "passenger",
            "schedule",
            "schedule__route",
            "schedule__bus",
        )
        .prefetch_related("passenger_details")
    )

    if date_from:
        try:
            report_bookings = report_bookings.filter(
                booked_at__date__gte=date.fromisoformat(date_from)
            )
        except ValueError:
            date_from = ""
    if date_to:
        try:
            report_bookings = report_bookings.filter(
                booked_at__date__lte=date.fromisoformat(date_to)
            )
        except ValueError:
            date_to = ""

    summary = report_bookings.aggregate(
        total_bookings=Count("id"),
        confirmed_revenue=Sum(
            "total_amount",
            filter=Q(status="CONFIRMED"),
        ),
    )

    context = {
        "bookings": report_bookings,
        "date_from": date_from,
        "date_to": date_to,
        "summary": summary,
    }
    return render(request, "dashboard/report.html", context)
@staff_member_required
def overview(request):
    today = timezone.localdate()
    bookings = Booking.objects.select_related(
        'passenger', 'schedule__route', 'schedule__bus'
    )
    upcoming_schedules = Schedule.objects.select_related('route', 'bus').filter(
        departure_date__gte=today, status='SCHEDULED', route__is_active=True,
        bus__is_active=True,
    ).order_by('departure_date', 'departure_time')

    return render(request, 'dashboard/overview.html', {
        'today': today,
        'counts': {
            'bookings': Booking.objects.count(),
            'confirmed': Booking.objects.filter(status='CONFIRMED').count(),
            'routes': Route.objects.filter(is_active=True).count(),
            'buses': Bus.objects.filter(is_active=True).count(),
            'passengers': User.objects.filter(role='PASSENGER').count(),
        },
        'paid_revenue': Booking.objects.filter(
            status='CONFIRMED', payment_status='PAID'
        ).aggregate(total=Sum('total_amount'))['total'],
        'recent_bookings': bookings.order_by('-booked_at')[:8],
        'upcoming_schedules': upcoming_schedules[:8],
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode

from accounts.models import User
from bookings.forms import TripSearchForm
from bookings.models import Booking
from .forms import BookingReportFilterForm
from transport.destinations import FEATURED_DESTINATION_SPECS, destination_image_for
from transport.models import Bus, Route, Schedule


def home(request):
    routes = {
        (route.origin.casefold(), route.destination.casefold()): route
        for route in Route.objects.filter(is_active=True).filter(
            Q(origin__iexact='Lagos', destination__iexact='Abuja')
            | Q(origin__iexact='Lagos', destination__iexact='Port Harcourt')
            | Q(origin__iexact='Abuja', destination__iexact='Enugu')
        )
    }
    featured_destinations = []
    for item in FEATURED_DESTINATION_SPECS:
        route = routes.get((item['origin'].casefold(), item['destination'].casefold()))
        origin = route.origin if route else item['origin']
        destination = route.destination if route else item['destination']
        featured_destinations.append({
            **item,
            'route': route,
            'origin': origin,
            'destination': destination,
            'search_url': f"{reverse('bookings:search_trips')}?{urlencode({'origin': origin, 'destination': destination, 'passengers': 1})}",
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
    ).select_related('route', 'bus').order_by('departure_date', 'departure_time')
    revenue = Booking.objects.filter(
        status='CONFIRMED',
    ).aggregate(total=Sum('total_amount'))['total']
    return render(request, 'dashboard/overview.html', {
        'today': today,
        'counts': {
            'bookings': Booking.objects.count(),
            'confirmed': Booking.objects.filter(status='CONFIRMED').count(),
            'today_departures': Schedule.objects.filter(
                departure_date=today,
                status='SCHEDULED',
                route__is_active=True,
                bus__is_active=True,
            ).count(),
            'routes': Route.objects.filter(is_active=True).count(),
            'buses': Bus.objects.filter(is_active=True).count(),
            'passengers': User.objects.filter(role='PASSENGER').count(),
        },
        'confirmed_revenue': revenue,
        'recent_bookings': Booking.objects.select_related(
            'passenger', 'schedule__route', 'schedule__bus'
        ).order_by('-booked_at')[:8],
        'upcoming_schedules': upcoming_departures[:8],
        'body_route': 'admin',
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
    page_obj = Paginator(bookings, 50).get_page(request.GET.get('page'))
    return render(request, 'dashboard/admin_booking_report.html', {
        'form': form,
        'bookings': page_obj.object_list,
        'page_obj': page_obj,
        'booking_count': booking_count,
        'paid_revenue': paid_revenue,
        'is_dashboard': True,
        'body_route': 'admin',
    })
