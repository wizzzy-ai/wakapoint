from datetime import date
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.permissions import admin_required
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
